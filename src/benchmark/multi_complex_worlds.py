"""
Generador y simulador de 4 escenarios complejos distintos (~40 obstáculos c/u, 18m x 14m,
recorridos largos 40-65 m) para demostrar navegación robusta en arquitecturas variadas:
  1. extreme_gauntlet  : Circuito chicane logística (52.75 m, ya generado)
  2. spiral_labyrinth  : Laberinto espiral concéntrico con pilares internos
  3. warehouse_u_traps : Almacén multi-bahía con trampas en U y pallets
  4. asteroid_slalom   : Campo denso estocástico con islas y barreras diagonales
"""

import json
import math
import random
import sys
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np

CURRENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CURRENT_DIR.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.benchmark.extreme_world import (
    WORLD_H,
    WORLD_W,
    build_extreme_gauntlet_layout,
    export_sdf_and_pgm,
    run_dwa_simulation,
)


def _perimeter_walls() -> List[Dict]:
    t = 0.20
    return [
        {"name": "north_wall", "cx": 0.0, "cy": WORLD_H / 2.0, "sx": WORLD_W, "sy": t},
        {"name": "south_wall", "cx": 0.0, "cy": -WORLD_H / 2.0, "sx": WORLD_W, "sy": t},
        {"name": "east_wall", "cx": WORLD_W / 2.0, "cy": 0.0, "sx": t, "sy": WORLD_H},
        {"name": "west_wall", "cx": -WORLD_W / 2.0, "cy": 0.0, "sx": t, "sy": WORLD_H},
    ]


def build_spiral_labyrinth_layout() -> Tuple[List[Dict], List[Dict], Tuple[float, float, float], Tuple[float, float]]:
    """Laberinto espiral concéntrico: obliga a recorrer el perímetro completo hasta el núcleo central."""
    boxes = _perimeter_walls()
    # Muros espirales dejando pasillos de ~2.3-2.5 m de ancho
    spiral_walls = [
        ("sp_s1", -1.2, -4.4, 15.4, 0.32),   # Desde X=-8.9 hasta +6.5 -> paso al este en X in [6.5, 8.9]
        ("sp_e1", 6.5, 0.1, 0.32, 9.0),      # Desde Y=-4.4 hasta +4.6 -> paso al norte en Y in [4.6, 6.9]
        ("sp_n1", 0.2, 4.6, 12.6, 0.32),     # Desde X=-6.1 hasta +6.5 -> paso al oeste en X in [-8.9, -6.1]
        ("sp_w1", -6.1, 1.3, 0.32, 6.6),     # Desde Y=-2.0 hasta +4.6 -> paso al sur en Y in [-4.4, -2.0]
        ("sp_s2", -1.1, -2.0, 10.0, 0.32),   # Desde X=-6.1 hasta +3.9 -> paso al este en X in [3.9, 6.5]
        ("sp_e2", 3.9, 0.2, 0.32, 4.4),      # Desde Y=-2.0 hasta +2.4 -> paso al norte en Y in [2.4, 4.6]
        ("sp_n2", 0.3, 2.4, 7.2, 0.32),      # Desde X=-3.3 hasta +3.9 -> entrada final al centro por oeste
    ]
    for name, cx, cy, sx, sy in spiral_walls:
        boxes.append({"name": name, "cx": cx, "cy": cy, "sx": sx, "sy": sy})

    # Cajas interiores adosadas a muros alternos para forzar slalom real (>1.15 m de paso libre)
    inner_boxes = [
        ("sp_bx1", -2.5, -6.35, 0.85, 0.60),
        ("sp_bx2", 3.2, -5.00, 0.90, 0.60),
        ("sp_bx3", 7.12, -0.5, 0.65, 0.95),
        ("sp_bx4", 2.0, 6.35, 0.95, 0.60),
        ("sp_bx5", -4.2, 5.20, 0.85, 0.60),
        ("sp_bx6", -8.30, 1.6, 0.65, 0.90),
        ("sp_bx7", -1.5, -2.55, 0.85, 0.55),
        ("sp_bx8", 5.88, 0.9, 0.60, 0.85),
        ("sp_bx9", -0.8, 4.05, 0.80, 0.50),
        ("sp_bx10", -3.8, 0.2, 0.65, 0.85),
    ]
    for name, cx, cy, sx, sy in inner_boxes:
        boxes.append({"name": name, "cx": cx, "cy": cy, "sx": sx, "sy": sy})

    cylinders = [
        ("sp_c1", -5.2, -5.05, 0.32),
        ("sp_c2", 0.4, -6.30, 0.32),
        ("sp_c3", 5.8, -5.20, 0.32),
        ("sp_c4", 8.20, -2.9, 0.34),
        ("sp_c5", 7.15, 2.5, 0.32),
        ("sp_c6", 5.0, 5.15, 0.32),
        ("sp_c7", -1.1, 6.30, 0.32),
        ("sp_c8", -7.05, 4.7, 0.34),
        ("sp_c9", -6.95, -0.9, 0.33),
        ("sp_c10", -4.4, -3.75, 0.32),
        ("sp_c11", 1.5, -2.60, 0.32),
        ("sp_c12", 4.55, -1.3, 0.31),
        ("sp_c13", 2.2, 3.00, 0.30),
        ("sp_c14", -5.45, 2.8, 0.32),
        ("sp_c15", -5.45, -0.4, 0.31),
        ("sp_c16", -1.7, 1.50, 0.32),
        ("sp_c17", 1.8, -1.25, 0.32),
        ("sp_c18", 2.9, 1.3, 0.31),
        ("sp_c19", -6.0, -6.35, 0.30),
        ("sp_c20", 8.20, 5.5, 0.32),
        ("sp_c21", -8.20, -2.9, 0.32),
        ("sp_c22", 0.3, -1.30, 0.30),
    ]
    cyls = [{"name": n, "cx": cx, "cy": cy, "r": r} for n, cx, cy, r in cylinders]
    return boxes, cyls, (-7.6, -5.6, 0.0), (0.6, 0.3)


def build_warehouse_u_traps_layout() -> Tuple[List[Dict], List[Dict], Tuple[float, float, float], Tuple[float, float]]:
    """Almacén multi-bahía con trampas en U reales que obligan escape largo (~48-55 m)."""
    boxes = _perimeter_walls()
    rack_specs = [
        # Trampa en U 1 (izquierda, abierta al OESTE, cerrada al este): robot inicia dentro -> retrocede al oeste y sube
        ("ut_w1_top", -4.2, 2.2, 4.8, 0.34),
        ("ut_w1_bot", -4.2, -2.2, 4.8, 0.34),
        ("ut_w1_back", -1.9, 0.0, 0.34, 4.74),
        # Cierre pasillo suroeste (obliga rodear por el norte en lugar de bajar por X=-7.5)
        ("ut_block_sw", -7.8, -3.5, 2.4, 0.34),
        ("ut_block_s1", -5.2, -4.6, 0.34, 4.8),
        # Trampa en U 2 (centro-sur, abierta al NORTE, cerrada al sur): obliga subir a rodear o cruzar por arriba
        ("ut_w2_left", 0.5, 0.1, 0.34, 7.6),
        ("ut_w2_bot", 2.7, -3.5, 4.74, 0.34),
        ("ut_w2_right", 4.9, 0.7, 0.34, 8.8),
        # Tabique superior derecho desde muro norte (Y=+7.0) hasta Y=+0.4 -> obliga bajar por el sur tras rodear X=4.9
        ("ut_block_ne", 7.1, 3.7, 0.34, 6.6),
        # Pallets y bloques dentro de bahías (siempre dejando >1.15 m de paso libre)
        ("ut_p1", -8.25, 1.5, 0.65, 0.80),
        ("ut_p2", -7.55, 5.3, 0.85, 0.60),
        ("ut_p3", -4.2, 5.7, 0.95, 0.65),
        ("ut_p4", -1.0, 5.4, 0.85, 0.65),
        ("ut_p5", -0.8, -1.2, 0.70, 0.85),
        ("ut_p6", -3.4, -5.7, 0.95, 0.65),
        ("ut_p7", 2.7, 2.2, 0.90, 0.75),
        ("ut_p8", 2.8, -1.3, 0.85, 0.70),
        ("ut_p9", 6.2, -1.6, 0.75, 0.85),
        ("ut_p10", 1.8, -5.6, 0.90, 0.65),
    ]
    for name, cx, cy, sx, sy in rack_specs:
        boxes.append({"name": name, "cx": cx, "cy": cy, "sx": sx, "sy": sy})

    cylinders = [
        ("ut_c1", -5.2, 0.7, 0.32),
        ("ut_c2", -3.4, -0.7, 0.32),
        ("ut_c3", -8.1, -0.9, 0.30),
        ("ut_c4", -6.9, 3.6, 0.30),
        ("ut_c5", -5.8, 4.7, 0.32),
        ("ut_c6", -2.5, 4.9, 0.34),
        ("ut_c7", -0.8, 2.8, 0.32),
        ("ut_c8", -0.8, -4.6, 0.34),
        ("ut_c9", -2.1, -6.1, 0.32),
        ("ut_c10", 1.6, 3.9, 0.34),
        ("ut_c11", 3.8, 0.7, 0.33),
        ("ut_c12", 1.8, -2.2, 0.33),
        ("ut_c13", 1.2, 5.8, 0.32),
        ("ut_c14", 3.9, 5.9, 0.33),
        ("ut_c15", 7.62, 2.9, 0.28),
        ("ut_c16", 6.55, 1.5, 0.30),
        ("ut_c17", 8.1, -3.5, 0.34),
        ("ut_c18", 5.8, -5.8, 0.33),
        ("ut_c19", -7.4, -5.7, 0.34),
        ("ut_c20", 3.6, -5.8, 0.31),
        ("ut_c21", 8.1, -0.8, 0.32),
    ]
    cyls = [{"name": n, "cx": cx, "cy": cy, "r": r} for n, cx, cy, r in cylinders]
    # Inicia dentro de U-trap 1 -> sale al oeste -> sube al norte -> baja bajo U2 -> sube por pasillo este hacia noreste!
    return boxes, cyls, (-3.1, 0.0, 0.0), (8.0, 5.4)


def build_asteroid_slalom_layout(seed: int = 108) -> Tuple[List[Dict], List[Dict], Tuple[float, float, float], Tuple[float, float]]:
    """Campo orgánico sin muros largos: 3 arrecifes diagonales densos + rocas dispersas para slalom en S (~48 m)."""
    boxes = _perimeter_walls()
    reef_blocks = [
        # Arrecife 1 (Oeste): bloquea Y in [-7.0, +2.8] alrededor de X ~ -4.5 -> obliga subir al norte
        ("ast_r1a", -4.7, -5.4, 1.3, 1.1),
        ("ast_r1b", -4.3, -3.2, 1.2, 1.2),
        ("ast_r1c", -4.6, -0.9, 1.3, 1.1),
        ("ast_r1d", -4.1, 1.5, 1.1, 1.3),
        # Arrecife 2 (Centro): bloquea Y in [-2.8, +7.0] alrededor de X ~ -0.1 -> obliga bajar al sur
        ("ast_r2a", -0.2, 5.4, 1.3, 1.1),
        ("ast_r2b", 0.2, 3.1, 1.2, 1.2),
        ("ast_r2c", -0.3, 0.8, 1.3, 1.1),
        ("ast_r2d", 0.1, -1.6, 1.1, 1.3),
        # Arrecife 3 (Este): bloquea Y in [-7.0, +2.8] alrededor de X ~ +4.3 -> obliga subir al norte
        ("ast_r3a", 4.1, -5.4, 1.3, 1.1),
        ("ast_r3b", 4.5, -3.1, 1.2, 1.2),
        ("ast_r3c", 4.2, -0.8, 1.3, 1.1),
        ("ast_r3d", 4.6, 1.6, 1.1, 1.3),
    ]
    for name, cx, cy, sx, sy in reef_blocks:
        boxes.append({"name": name, "cx": cx, "cy": cy, "sx": sx, "sy": sy})

    reef_sealers = [
        ("ast_s1", -4.5, -6.4, 0.55), ("ast_s2", -4.5, -4.3, 0.55), ("ast_s3", -4.5, -2.0, 0.55), ("ast_s4", -4.3, 0.3, 0.55),
        ("ast_s5", 0.0, 6.4, 0.55), ("ast_s6", 0.0, 4.2, 0.55), ("ast_s7", -0.1, 1.9, 0.55), ("ast_s8", -0.1, -0.4, 0.55),
        ("ast_s9", 4.3, -6.4, 0.55), ("ast_s10", 4.3, -4.2, 0.55), ("ast_s11", 4.4, -1.9, 0.55), ("ast_s12", 4.4, 0.4, 0.55),
    ]
    cylinders: List[Dict] = [{"name": n, "cx": cx, "cy": cy, "r": r} for n, cx, cy, r in reef_sealers]

    rng = random.Random(seed)
    start_xy = (-7.5, -5.2)
    goal_xy = (7.5, -4.8)

    attempts = 0
    while len(cylinders) < 36 and attempts < 5000:
        attempts += 1
        cx = rng.uniform(-8.0, 8.0)
        cy = rng.uniform(-6.0, 6.0)
        r = rng.uniform(0.28, 0.38)

        if math.hypot(cx - start_xy[0], cy - start_xy[1]) < 1.25:
            continue
        if math.hypot(cx - goal_xy[0], cy - goal_xy[1]) < 1.25:
            continue

        # Dejar pasillos libres >= 1.15 m entre rocas dispersas y cualquier bloque/cilindro
        ok = True
        for b in boxes:
            dx = max(abs(cx - b["cx"]) - b["sx"] / 2.0, 0.0)
            dy = max(abs(cy - b["cy"]) - b["sy"] / 2.0, 0.0)
            if math.hypot(dx, dy) < r + 1.05:
                ok = False
                break
        if not ok:
            continue
        for c in cylinders:
            if math.hypot(cx - c["cx"], cy - c["cy"]) < r + c["r"] + 1.05:
                ok = False
                break
        if ok:
            cylinders.append({"name": f"ast_c{len(cylinders)+1:02d}", "cx": cx, "cy": cy, "r": r})

    return boxes, cylinders, (start_xy[0], start_xy[1], math.pi / 2.0), goal_xy


WORLD_SPECS = [
    {
        "key": "extreme_gauntlet",
        "title": "1. Chicane Logística",
        "subtitle": "Tabiques Alternos + Pilares",
        "color": "#00e5ff",
        "builder": lambda: (*build_extreme_gauntlet_layout(), (-7.6, -5.4, math.pi / 2.0), (7.6, 5.2)),
    },
    {
        "key": "spiral_labyrinth",
        "title": "2. Laberinto Espiral",
        "subtitle": "Corredores Concéntricos",
        "color": "#2ecc71",
        "builder": build_spiral_labyrinth_layout,
    },
    {
        "key": "warehouse_u_traps",
        "title": "3. Almacén Trampas en U",
        "subtitle": "Bahías Bloqueadas + Pallets",
        "color": "#ffb703",
        "builder": build_warehouse_u_traps_layout,
    },
    {
        "key": "asteroid_slalom",
        "title": "4. Bosque Denso OOD",
        "subtitle": "Slalom Estocástico + Islas",
        "color": "#ff4d6d",
        "builder": build_asteroid_slalom_layout,
    },
]


def generate_and_solve_all_4_worlds() -> List[Dict]:
    """Genera los 4 mundos complejos SDF/PGM y ejecuta navegación cerrada en cada uno."""
    results = []
    for idx, spec in enumerate(WORLD_SPECS):
        key = spec["key"]
        boxes, cylinders, start_pose, goal_xy = spec["builder"]()
        sdf_path = PROJECT_ROOT / "worlds" / f"{key}_world.sdf"
        pgm_path = PROJECT_ROOT / "data" / "maps" / f"{key}.pgm"
        yaml_path = PROJECT_ROOT / "data" / "maps" / f"{key}.yaml"
        npz_path = PROJECT_ROOT / "data" / "demonstrations" / f"{key}_nav2.npz"

        grid_bottom_up = export_sdf_and_pgm(boxes, cylinders, sdf_path, pgm_path, yaml_path)
        n_obs = len(boxes) - 4 + len(cylinders)
        print(f"======================================================================")
        print(f"--> [{spec['title']}] Generado {sdf_path.name}: {n_obs} obstáculos interiores + 4 muros")

        sim = run_dwa_simulation(boxes, cylinders, grid_bottom_up, start_pose, goal_xy, max_steps=3200)
        metadata = {
            "world_name": f"{key}_world",
            "title": spec["title"],
            "subtitle": spec["subtitle"],
            "world_size_m": [WORLD_W, WORLD_H],
            "num_obstacles": n_obs,
            "num_walls": 4,
            "start_pose": list(start_pose),
            "goal_xy": list(goal_xy),
            "path_length_m": sim["path_length_m"],
            "duration_s": sim["duration_s"],
            "turn_deg": sim["turn_deg"],
            "end_error_m": sim["end_error_m"],
            "min_phys_dist_m": sim["min_phys_dist_m"],
            "min_lidar_m": sim["min_lidar_m"],
        }
        np.savez_compressed(
            npz_path,
            observations=sim["observations"],
            actions=sim["actions"],
            poses=sim["poses"],
            goal=sim["goal"],
            global_path=sim["global_path"],
            episode_ids=np.full(len(sim["actions"]), 900 + idx, dtype=np.int32),
            metadata=json.dumps(metadata),
        )
        print(
            f"    Ruta: {sim['path_length_m']:.2f} m | Tiempo: {sim['duration_s']:.1f} s | "
            f"Giro: {sim['turn_deg']:.0f}° | Err Meta: {sim['end_error_m']:.3f} m | "
            f"Min LiDAR: {sim['min_lidar_m']:.2f} m | Margen +{sim['net_margin_m']:.3f} m"
        )
        results.append({**spec, **sim, "num_obstacles": n_obs, "sdf_path": sdf_path, "pgm_path": pgm_path, "npz_path": npz_path})

    return results


if __name__ == "__main__":
    generate_and_solve_all_4_worlds()
