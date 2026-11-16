"""
Tests unitarios para el módulo de inferencia en tiempo real y seguridad (Fase 3).
"""

import numpy as np
import pytest

from src.inference.safety_monitor import SafetyMonitor


def test_safety_monitor_normal():
    monitor = SafetyMonitor(emergency_distance=0.15, slowdown_distance=0.30, goal_tolerance=0.25)
    action = np.array([0.25, 0.1], dtype=np.float32)

    # Robot lejos de obstáculos y de la meta
    filtered, status = monitor.filter_action(
        predicted_action=action,
        min_lidar_distance=1.5,
        distance_to_goal=2.0,
    )

    assert status == "NORMAL"
    assert filtered[0] == pytest.approx(0.25)
    assert filtered[1] == pytest.approx(0.1)


def test_safety_monitor_goal_reached():
    monitor = SafetyMonitor(goal_tolerance=0.25)
    action = np.array([0.20, 0.5], dtype=np.float32)

    # Robot dentro del umbral de meta (distancia <= 0.25m)
    filtered, status = monitor.filter_action(
        predicted_action=action,
        min_lidar_distance=1.0,
        distance_to_goal=0.18,
    )

    assert status == "GOAL_REACHED"
    assert filtered[0] == 0.0
    assert filtered[1] == 0.0


def test_safety_monitor_slowdown():
    monitor = SafetyMonitor(emergency_distance=0.15, slowdown_distance=0.30, goal_tolerance=0.25)
    action = np.array([0.30, 0.2], dtype=np.float32)

    # Obstáculo cercano (0.22m, entre 0.15 y 0.30)
    filtered, status = monitor.filter_action(
        predicted_action=action,
        min_lidar_distance=0.22,
        distance_to_goal=1.5,
    )

    assert status == "SLOWDOWN"
    # Velocidad lineal reducida respecto a la predicción original
    assert filtered[0] < 0.30
    assert filtered[0] > 0.0


def test_safety_monitor_emergency_stop():
    monitor = SafetyMonitor(emergency_distance=0.15, slowdown_distance=0.30, goal_tolerance=0.25)
    action = np.array([0.30, 0.0], dtype=np.float32)

    # Obstáculo crítico inminente (0.10m < 0.15m)
    filtered, status = monitor.filter_action(
        predicted_action=action,
        min_lidar_distance=0.10,
        distance_to_goal=1.5,
    )

    assert status == "EMERGENCY_STOP"
    assert filtered[0] == 0.0  # Detención lineal inmediata
    assert filtered[1] != 0.0  # Giro de escape activo
