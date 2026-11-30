#!/usr/bin/env python3
"""Renderizador 3D headless en Gazebo Harmonic (Ogre2 EGL) para los 4 mundos complejos.

Ejecutar DENTRO del contenedor Docker (con ROS 2 Jazzy + gz-sim8 + gz.transport13):
  docker exec robotica_inteligente_grado env -u DISPLAY bash -c \
    "source /opt/ros/jazzy/setup.bash && python3 /home/developer/p2/scripts/render_gazebo_views.py"

Produce pares sincronizados de frames reales del simulador para cada escenario:
  data/gazebo_frames/{key}/iso_{i:03d}.png   (800x520 Vista Isométrica 3D del mapa completo)
  data/gazebo_frames/{key}/chase_{i:03d}.png (640x420 Cámara 3ª Persona siguiendo TurtleBot 4)
"""

import argparse
import json
import math
import os
import re
import signal
import subprocess
import sys
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image as PILImage

import gz.msgs10.boolean_pb2 as boolean_pb2
import gz.msgs10.image_pb2 as image_pb2
import gz.msgs10.pose_pb2 as pose_pb2
import gz.msgs10.world_control_pb2 as world_control_pb2
import gz.transport13 as gz_transport


PROJECT_ROOT = Path(__file__).resolve().parent.parent
WORLDS_DIR = PROJECT_ROOT / "worlds"
DEMO_DIR = PROJECT_ROOT / "data" / "demonstrations"
OUT_DIR = PROJECT_ROOT / "data" / "gazebo_frames"

WORLD_KEYS = [
    "extreme_gauntlet",
    "spiral_labyrinth",
    "warehouse_u_traps",
    "asteroid_slalom",
]


def rpy_to_quat(roll: float, pitch: float, yaw: float) -> Tuple[float, float, float, float]:
    """Convierte (roll, pitch, yaw) en radianes a cuaternión (x, y, z, w)."""
    cr, sr = math.cos(roll * 0.5), math.sin(roll * 0.5)
    cp, sp = math.cos(pitch * 0.5), math.sin(pitch * 0.5)
    cy, sy = math.cos(yaw * 0.5), math.sin(yaw * 0.5)
    qx = sr * cp * cy - cr * sp * sy
    qy = cr * sp * cy + sr * cp * sy
    qz = cr * cp * sy - sr * sp * cy
    qw = cr * cp * cy + sr * sp * sy
    return (qx, qy, qz, qw)


def build_static_tb4_sdf(tmp_dir: Path) -> str:
    """Compila el modelo oficial TurtleBot 4 desde ROS 2 xacro en modo cinemático (<static>true</static>)."""
    xacro_file = "/opt/ros/jazzy/share/turtlebot4_description/urdf/standard/turtlebot4.urdf.xacro"
    urdf_path = tmp_dir / "tb4.urdf"
    sdf_path = tmp_dir / "tb4.sdf"
    subprocess.run(
        ["bash", "-lc", f"source /opt/ros/jazzy/setup.bash && xacro {xacro_file} > {urdf_path} && gz sdf -p {urdf_path} > {sdf_path}"],
        check=True,
    )
    sdf_text = sdf_path.read_text(encoding="utf-8")
    # Extraer <model name='turtlebot4'> ... </model>
    m = re.search(r"(<model\b[^>]*>.*</model>)", sdf_text, flags=re.DOTALL)
    if not m:
        raise RuntimeError("No se pudo extraer <model> desde tb4.sdf")
    model_xml = m.group(1)
    model_xml = re.sub(r"<model\s+name=['\"][^'\"]*['\"]>", '<model name="tb4_vis">', model_xml, count=1)
    model_xml = model_xml.replace('<model name="tb4_vis">', '<model name="tb4_vis">\n      <static>true</static>', 1)
    # Limpiar posibles tags no críticos y fijar pose inicial neutra
    return model_xml


def enhance_world_sdf(src_sdf: Path, goal_xy: Tuple[float, float], start_xy: Tuple[float, float], tb4_model_xml: str, out_sdf: Path) -> str:
    """Inyecta iluminación realista Gazebo Harmonic, baliza de meta/inicio, TurtleBot 4 y 2 cámaras Ogre2."""
    tree = ET.parse(src_sdf)
    root = tree.getroot()
    world_el = root.find("world")
    if world_el is None:
        raise RuntimeError(f"No se encontró <world> en {src_sdf}")
    world_name = world_el.attrib.get("name", src_sdf.stem)

    # Paso físico ligero en modo renderizado determinista (no requiere ODE fino)
    for ph in world_el.findall("physics"):
        for mss in ph.findall("max_step_size"):
            mss.text = "0.02"
        for rtf in ph.findall("real_time_factor"):
            rtf.text = "1.0"
        for rtur in ph.findall("real_time_update_rate"):
            rtur.text = "50"

    # Mejorar plano de suelo (ajustado a arena 18.4x14.4 para resaltar perímetro contra fondo oscuro Gazebo)
    for model_el in world_el.findall("model"):
        mname = model_el.attrib.get("name", "")
        if mname == "ground_plane":
            for geom in model_el.findall(".//plane/size"):
                geom.text = "18.4 14.4"
            mat = model_el.find("./link/visual/material")
            if mat is not None:
                mat.clear()
                amb = ET.SubElement(mat, "ambient")
                amb.text = "0.28 0.31 0.36 1"
                dif = ET.SubElement(mat, "diffuse")
                dif.text = "0.33 0.36 0.41 1"
                spec = ET.SubElement(mat, "specular")
                spec.text = "0.10 0.10 0.12 1"
        elif mname in {"north_wall", "south_wall", "east_wall", "west_wall"} or "wall" in mname or "baffle" in mname or "sp_s" in mname or "sp_e" in mname or "sp_n" in mname or "sp_w" in mname or "_w" in mname or "_block" in mname:
            mat = model_el.find("./link/visual/material")
            if mat is not None:
                for tag in ("ambient", "diffuse"):
                    el = mat.find(tag)
                    if el is not None:
                        el.text = "0.56 0.61 0.69 1"

    # Reemplazar/inyectar escena con sombras y rejilla visible + baliza limpia sin poste central
    extra_xml = f"""
    <scene>
      <ambient>0.68 0.70 0.75 1</ambient>
      <background>0.10 0.13 0.18 1</background>
      <shadows>true</shadows>
      <grid>true</grid>
    </scene>
    <light type="directional" name="fill_light">
      <cast_shadows>false</cast_shadows>
      <pose>-8 8 10 0 0 0</pose>
      <diffuse>0.40 0.42 0.48 1</diffuse>
      <direction>0.6 -0.5 -0.7</direction>
    </light>
    <model name="start_beacon">
      <static>true</static>
      <pose>{start_xy[0]:.3f} {start_xy[1]:.3f} 0.008 0 0 0</pose>
      <link name="link">
        <visual name="pad">
          <geometry><cylinder><radius>0.38</radius><length>0.014</length></cylinder></geometry>
          <material><ambient>0.0 0.75 0.90 1</ambient><diffuse>0.0 0.85 1.0 1</diffuse><emissive>0.0 0.45 0.60 1</emissive></material>
        </visual>
      </link>
    </model>
    <model name="goal_beacon">
      <static>true</static>
      <pose>{goal_xy[0]:.3f} {goal_xy[1]:.3f} 0.0 0 0 0</pose>
      <link name="link">
        <visual name="outer_pad">
          <pose>0 0 0.010 0 0 0</pose>
          <geometry><cylinder><radius>0.50</radius><length>0.016</length></cylinder></geometry>
          <material><ambient>0.05 0.75 0.35 1</ambient><diffuse>0.10 0.95 0.45 1</diffuse><emissive>0.05 0.55 0.25 1</emissive></material>
        </visual>
        <visual name="float_orb">
          <pose>0 0 1.25 0 0 0</pose>
          <geometry><sphere><radius>0.22</radius></sphere></geometry>
          <material><ambient>0.15 1.0 0.55 1</ambient><diffuse>0.20 1.0 0.65 1</diffuse><emissive>0.15 0.90 0.45 1</emissive></material>
        </visual>
      </link>
    </model>
    <model name="iso_cam">
      <static>true</static>
      <pose>0.0 -13.2 13.8 0 0.79 1.5708</pose>
      <link name="link">
        <sensor name="iso_sensor" type="camera">
          <always_on>true</always_on>
          <update_rate>24</update_rate>
          <topic>/world/{world_name}/iso_cam</topic>
          <camera>
            <horizontal_fov>1.08</horizontal_fov>
            <image><width>800</width><height>520</height><format>R8G8B8</format></image>
            <clip><near>0.1</near><far>100</far></clip>
          </camera>
        </sensor>
      </link>
    </model>
    <model name="chase_cam">
      <static>true</static>
      <pose>{start_xy[0] - 2.0:.3f} {start_xy[1]:.3f} 1.68 0 0.56 0</pose>
      <link name="link">
        <sensor name="chase_sensor" type="camera">
          <always_on>true</always_on>
          <update_rate>24</update_rate>
          <topic>/world/{world_name}/chase_cam</topic>
          <camera>
            <horizontal_fov>1.18</horizontal_fov>
            <image><width>640</width><height>420</height><format>R8G8B8</format></image>
            <clip><near>0.1</near><far>80</far></clip>
          </camera>
        </sensor>
      </link>
    </model>
    {tb4_model_xml}
    """
    base_xml = ET.tostring(root, encoding="unicode")
    patched_xml = base_xml.replace("</world>", f"{extra_xml}\n  </world>")
    out_sdf.write_text(patched_xml, encoding="utf-8")
    return world_name


class CamBuffer:
    def __init__(self):
        self.lock = threading.Lock()
        self.latest_rgb = None
        self.seq = 0

    def cb(self, msg: image_pb2.Image):
        arr = np.frombuffer(msg.data, dtype=np.uint8).reshape((msg.height, msg.width, 3)).copy()
        with self.lock:
            self.latest_rgb = arr
            self.seq += 1

    def snapshot(self):
        with self.lock:
            return None if self.latest_rgb is None else self.latest_rgb.copy(), self.seq


def set_entity_pose(node, world_name: str, model_name: str, x: float, y: float, z: float, roll: float, pitch: float, yaw: float):
    req = pose_pb2.Pose()
    req.name = model_name
    req.position.x = float(x)
    req.position.y = float(y)
    req.position.z = float(z)
    qx, qy, qz, qw = rpy_to_quat(roll, pitch, yaw)
    req.orientation.x = qx
    req.orientation.y = qy
    req.orientation.z = qz
    req.orientation.w = qw
    res = boolean_pb2.Boolean()
    ok, _ = node.request(f"/world/{world_name}/set_pose", req, pose_pb2.Pose, boolean_pb2.Boolean, 1500)
    return ok


def render_world(key: str, num_frames: int, tb4_model_xml: str, tmp_dir: Path):
    src_sdf = WORLDS_DIR / f"{key}_world.sdf"
    npz_path = DEMO_DIR / f"{key}_nav2.npz"
    if not src_sdf.exists() or not npz_path.exists():
        raise FileNotFoundError(f"Falta {src_sdf} o {npz_path}")

    d = np.load(npz_path, allow_pickle=True)
    poses = d["poses"]
    goal_xy = tuple(float(v) for v in d["goal"])
    start_xy = (float(poses[0, 0]), float(poses[0, 1]))

    render_sdf = tmp_dir / f"{key}_render.sdf"
    world_name = enhance_world_sdf(src_sdf, goal_xy, start_xy, tb4_model_xml, render_sdf)

    out_world_dir = OUT_DIR / key
    out_world_dir.mkdir(parents=True, exist_ok=True)

    # Limpiar frames viejos si los hubiera
    for old_f in out_world_dir.glob("*.png"):
        old_f.unlink()

    env = os.environ.copy()
    env.pop("DISPLAY", None)
    env["GZ_SIM_RESOURCE_PATH"] = (
        "/opt/ros/jazzy/share/turtlebot4_description/..:"
        "/opt/ros/jazzy/share/irobot_create_description/..:"
        + env.get("GZ_SIM_RESOURCE_PATH", "")
    )

    proc = subprocess.Popen(
        ["gz", "sim", "-s", "--headless-rendering", str(render_sdf)],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )

    try:
        node = gz_transport.Node()
        iso_buf = CamBuffer()
        chase_buf = CamBuffer()
        node.subscribe(image_pb2.Image, f"/world/{world_name}/iso_cam", iso_buf.cb)
        node.subscribe(image_pb2.Image, f"/world/{world_name}/chase_cam", chase_buf.cb)

        def step_world(steps: int = 3):
            wc = world_control_pb2.WorldControl()
            wc.pause = True
            wc.multi_step = steps
            node.request(f"/world/{world_name}/control", wc, world_control_pb2.WorldControl, boolean_pb2.Boolean, 3000)

        # Arrancar servidor y disparar primeros ticks para inicializar Ogre2 + cámaras
        t0 = time.time()
        while time.time() - t0 < 25.0:
            step_world(3)
            iso_img, _ = iso_buf.snapshot()
            ch_img, _ = chase_buf.snapshot()
            if iso_img is not None and ch_img is not None:
                break
            time.sleep(0.15)
        else:
            raise TimeoutError(f"Cámaras Gazebo no respondieron para {key}")

        frame_indices = np.linspace(0, len(poses) - 1, num_frames, dtype=int)
        # Yaw suavizado circular para chase_cam cinematográfica sin giros bruscos
        cam_cx, cam_sy = math.cos(float(poses[0, 2])), math.sin(float(poses[0, 2]))

        (out_world_dir / "manifest.json").write_text(
            json.dumps({"world_key": key, "num_frames": num_frames, "pose_indices": frame_indices.tolist()}),
            encoding="utf-8",
        )

        for f_i, p_idx in enumerate(frame_indices):
            rx, ry, rth = float(poses[p_idx, 0]), float(poses[p_idx, 1]), float(poses[p_idx, 2])
            cam_cx = 0.65 * cam_cx + 0.35 * math.cos(rth)
            cam_sy = 0.65 * cam_sy + 0.35 * math.sin(rth)
            cam_yaw = math.atan2(cam_sy, cam_cx)

            ch_x = rx - 2.15 * math.cos(cam_yaw)
            ch_y = ry - 2.15 * math.sin(cam_yaw)

            _, seq_iso_before = iso_buf.snapshot()
            _, seq_ch_before = chase_buf.snapshot()

            set_entity_pose(node, world_name, "tb4_vis", rx, ry, 0.0, 0.0, 0.0, rth)
            set_entity_pose(node, world_name, "chase_cam", ch_x, ch_y, 1.68, 0.0, 0.56, cam_yaw)
            # Avance determinista de 5 pasos (0.10 s sim -> >2 ticks a 24 Hz): 0% lag
            step_world(5)

            w_t0 = time.time()
            while time.time() - w_t0 < 3.0:
                iso_img, s_iso = iso_buf.snapshot()
                ch_img, s_ch = chase_buf.snapshot()
                if s_iso >= seq_iso_before + 2 and s_ch >= seq_ch_before + 2:
                    break
                time.sleep(0.01)

            if iso_img is not None:
                PILImage.fromarray(iso_img).save(out_world_dir / f"iso_{f_i:03d}.png", compress_level=1)
            if ch_img is not None:
                PILImage.fromarray(ch_img).save(out_world_dir / f"chase_{f_i:03d}.png", compress_level=1)

        print(f"OK Gazebo 3D [{key}]: {num_frames} pares (iso + chase) guardados en {out_world_dir}", flush=True)
    finally:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--worlds", nargs="*", default=WORLD_KEYS)
    parser.add_argument("--num-frames", type=int, default=90)
    args = parser.parse_args()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        tmp_dir = Path(td)
        tb4_model_xml = build_static_tb4_sdf(tmp_dir)
        for key in args.worlds:
            render_world(key, args.num_frames, tb4_model_xml, tmp_dir)


if __name__ == "__main__":
    main()
