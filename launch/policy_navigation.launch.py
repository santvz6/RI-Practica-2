#!/usr/bin/env python3
"""
Archivo de lanzamiento ROS 2 para el controlador de navegación reactiva por imitación.
"""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from pathlib import Path


def generate_launch_description():
    pkg_dir = Path(__file__).resolve().parent.parent
    default_model = str(pkg_dir / "checkpoints" / "best_policy_cnn.pth")

    model_arg = DeclareLaunchArgument(
        "model_path",
        default_value=default_model,
        description="Ruta absoluta o relativa al checkpoint PyTorch del modelo entrenado.",
    )
    rate_arg = DeclareLaunchArgument(
        "rate_hz",
        default_value="15.0",
        description="Frecuencia de control del bucle de inferencia (Hz).",
    )
    tolerance_arg = DeclareLaunchArgument(
        "goal_tolerance",
        default_value="0.25",
        description="Tolerancia de distancia a la meta para considerar éxito (m).",
    )
    safety_arg = DeclareLaunchArgument(
        "enable_safety",
        default_value="true",
        description="Activar monitor de seguridad reflexivo ante colisiones inminentes.",
    )
    cognitive_arg = DeclareLaunchArgument(
        "cognitive_map",
        default_value="false",
        description="Activar navegador cognitivo Gen 5 (mapa online vacio en t=0 sin mapa previo).",
    )

    nav_node = Node(
        package=None,
        executable=str(pkg_dir / "src" / "inference" / "policy_navigator_node.py"),
        name="policy_navigator_node",
        output="screen",
        parameters=[{
            "use_sim_time": True,
            "model_path": LaunchConfiguration("model_path"),
            "rate_hz": LaunchConfiguration("rate_hz"),
            "goal_tolerance": LaunchConfiguration("goal_tolerance"),
            "enable_safety": LaunchConfiguration("enable_safety"),
            "cognitive_map": LaunchConfiguration("cognitive_map"),
        }],
    )

    return LaunchDescription([
        model_arg,
        rate_arg,
        tolerance_arg,
        safety_arg,
        cognitive_arg,
        nav_node,
    ])
