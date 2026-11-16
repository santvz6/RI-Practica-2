"""
Generador procedural de mundos SDF para Gazebo Harmonic con distribución aleatoria de obstáculos.
Permite evaluar la capacidad de generalización ante escenarios nunca vistos (Out-of-Distribution).
"""

import math
import random
from pathlib import Path
from typing import List, Optional, Tuple


class WorldGenerator:
    """Genera archivos de mundo SDF para Gazebo con obstáculos estocásticos no vistos."""

    def __init__(
        self,
        world_size: Tuple[float, float] = (8.0, 8.0),
        num_obstacles: int = 12,
        min_obstacle_radius: float = 0.25,
        max_obstacle_radius: float = 0.45,
        robot_safe_radius: float = 1.0,
        seed: Optional[int] = 42,
    ):
        self.size_x, self.size_y = world_size
        self.num_obstacles = num_obstacles
        self.min_r = min_obstacle_radius
        self.max_r = max_obstacle_radius
        self.robot_safe_radius = robot_safe_radius
        self.seed = seed

    def generate_obstacles(self) -> List[Tuple[float, float, float, str]]:
        """
        Genera posiciones y dimensiones válidas sin solapamiento con el robot en el origen.

        Returns:
            List[Tuple[x, y, radius_or_size, shape_type]]: Lista de obstáculos ('cylinder' o 'box').
        """
        if self.seed is not None:
            random.seed(self.seed)

        obstacles = []
        margin = 0.8
        min_x, max_x = -self.size_x / 2.0 + margin, self.size_x / 2.0 - margin
        min_y, max_y = -self.size_y / 2.0 + margin, self.size_y / 2.0 - margin

        attempts = 0
        max_attempts = 1000

        while len(obstacles) < self.num_obstacles and attempts < max_attempts:
            attempts += 1
            x = random.uniform(min_x, max_x)
            y = random.uniform(min_y, max_y)

            # Evitar zona de inicio del robot en (0, 0)
            if math.hypot(x, y) < self.robot_safe_radius:
                continue

            shape_type = random.choice(["cylinder", "box"])
            radius = random.uniform(self.min_r, self.max_r)

            # Evitar solapamiento con obstáculos ya existentes
            overlap = False
            for ox, oy, orad, _ in obstacles:
                if math.hypot(x - ox, y - oy) < (radius + orad + 0.5):
                    overlap = True
                    break

            if not overlap:
                obstacles.append((x, y, radius, shape_type))

        return obstacles

    def build_sdf(self, obstacles: List[Tuple[float, float, float, str]], world_name: str = "unseen_eval_world") -> str:
        """Construye el XML SDF 1.9 compatible con Gazebo Harmonic."""
        half_x = self.size_x / 2.0
        half_y = self.size_y / 2.0
        wall_h = 1.0
        wall_thick = 0.15

        sdf = f"""<?xml version="1.0" ?>
<sdf version="1.9">
  <world name="{world_name}">
    <physics type="ode">
      <max_step_size>0.001</max_step_size>
      <real_time_factor>1.0</real_time_factor>
      <real_time_update_rate>1000</real_time_update_rate>
    </physics>

    <plugin filename="gz-sim-physics-system" name="gz::sim::systems::Physics"/>
    <plugin filename="gz-sim-user-commands-system" name="gz::sim::systems::UserCommands"/>
    <plugin filename="gz-sim-scene-broadcaster-system" name="gz::sim::systems::SceneBroadcaster"/>
    <plugin filename="gz-sim-sensors-system" name="gz::sim::systems::Sensors">
      <render_engine>ogre2</render_engine>
    </plugin>

    <light type="directional" name="sun">
      <cast_shadows>true</cast_shadows>
      <pose>0 0 10 0 0 0</pose>
      <diffuse>0.8 0.8 0.8 1</diffuse>
      <specular>0.2 0.2 0.2 1</specular>
      <direction>-0.5 0.1 -0.9</direction>
    </light>

    <model name="ground_plane">
      <static>true</static>
      <link name="link">
        <collision name="collision">
          <geometry><plane><normal>0 0 1</normal><size>{self.size_x * 2} {self.size_y * 2}</size></plane></geometry>
        </collision>
        <visual name="visual">
          <geometry><plane><normal>0 0 1</normal><size>{self.size_x * 2} {self.size_y * 2}</size></plane></geometry>
          <material><ambient>0.8 0.8 0.8 1</ambient><diffuse>0.8 0.8 0.8 1</diffuse></material>
        </visual>
      </link>
    </model>

    <!-- Muros Perimetrales del Recinto -->
    <model name="north_wall">
      <static>true</static>
      <pose>0 {half_y} {wall_h / 2} 0 0 0</pose>
      <link name="link">
        <collision name="collision"><geometry><box><size>{self.size_x} {wall_thick} {wall_h}</size></box></geometry></collision>
        <visual name="visual"><geometry><box><size>{self.size_x} {wall_thick} {wall_h}</size></box></geometry><material><ambient>0.5 0.5 0.5 1</ambient></material></visual>
      </link>
    </model>
    <model name="south_wall">
      <static>true</static>
      <pose>0 {-half_y} {wall_h / 2} 0 0 0</pose>
      <link name="link">
        <collision name="collision"><geometry><box><size>{self.size_x} {wall_thick} {wall_h}</size></box></geometry></collision>
        <visual name="visual"><geometry><box><size>{self.size_x} {wall_thick} {wall_h}</size></box></geometry><material><ambient>0.5 0.5 0.5 1</ambient></material></visual>
      </link>
    </model>
    <model name="east_wall">
      <static>true</static>
      <pose>{half_x} 0 {wall_h / 2} 0 0 0</pose>
      <link name="link">
        <collision name="collision"><geometry><box><size>{wall_thick} {self.size_y} {wall_h}</size></box></geometry></collision>
        <visual name="visual"><geometry><box><size>{wall_thick} {self.size_y} {wall_h}</size></box></geometry><material><ambient>0.5 0.5 0.5 1</ambient></material></visual>
      </link>
    </model>
    <model name="west_wall">
      <static>true</static>
      <pose>{-half_x} 0 {wall_h / 2} 0 0 0</pose>
      <link name="link">
        <collision name="collision"><geometry><box><size>{wall_thick} {self.size_y} {wall_h}</size></box></geometry></collision>
        <visual name="visual"><geometry><box><size>{wall_thick} {self.size_y} {wall_h}</size></box></geometry><material><ambient>0.5 0.5 0.5 1</ambient></material></visual>
      </link>
    </model>
"""

        # Añadir obstáculos estocásticos
        for idx, (ox, oy, size, shape) in enumerate(obstacles):
            obs_name = f"obstacle_{idx:02d}_{shape}"
            z_pos = wall_h / 2.0

            if shape == "cylinder":
                geom_xml = f"<cylinder><radius>{size:.3f}</radius><length>{wall_h}</length></cylinder>"
            else:
                geom_xml = f"<box><size>{size * 2:.3f} {size * 2:.3f} {wall_h}</size></box>"

            sdf += f"""
    <model name="{obs_name}">
      <static>true</static>
      <pose>{ox:.3f} {oy:.3f} {z_pos:.3f} 0 0 0</pose>
      <link name="link">
        <collision name="collision"><geometry>{geom_xml}</geometry></collision>
        <visual name="visual">
          <geometry>{geom_xml}</geometry>
          <material><ambient>0.8 0.2 0.2 1</ambient><diffuse>0.8 0.2 0.2 1</diffuse></material>
        </visual>
      </link>
    </model>"""

        sdf += "\n  </world>\n</sdf>\n"
        return sdf

    def save_world(self, output_path: str = "worlds/unseen_evaluation_world.sdf") -> str:
        """Genera y guarda el archivo de mundo en disco."""
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        obstacles = self.generate_obstacles()
        sdf_content = self.build_sdf(obstacles, world_name=path.stem)

        path.write_text(sdf_content, encoding="utf-8")
        return str(path.resolve())
