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


def test_safety_monitor_directional_rear_wall_unblock():
    monitor = SafetyMonitor(emergency_distance=0.20, slowdown_distance=0.35, goal_tolerance=0.25)
    # Obstáculo a 0.17 m detrás del robot (-180 deg) y vía delantera (+90 deg) totalmente despejada
    raw = np.full(360, 3.0, dtype=np.float32)
    raw[260:280] = 0.17  # Índice ~270 corresponde a +-pi (atrás) en [-pi/2, 3*pi/2)
    action = np.array([0.20, 0.0], dtype=np.float32)

    filtered, status = monitor.filter_action(action, min_lidar_distance=0.17, distance_to_goal=2.0, raw_lidar=raw)
    assert status == "SLOWDOWN"
    assert filtered[0] > 0.0  # No debe quedar bloqueado en el sitio si el frente está libre


def test_safety_monitor_emergency_hysteresis_no_chatter():
    monitor = SafetyMonitor(emergency_distance=0.20, slowdown_distance=0.35, goal_tolerance=0.25)
    raw_l = np.full(360, 2.0, dtype=np.float32)
    raw_l[90] = 0.17
    raw_l[100:200] = 2.2  # Izquierda ligeramente más libre
    f1, s1 = monitor.filter_action(np.array([0.2, 0.0]), min_lidar_distance=0.17, distance_to_goal=2.0, raw_lidar=raw_l)

    raw_r = raw_l.copy()
    raw_r[100:200] = 1.8
    raw_r[0:80] = 2.2     # Siguiente paso cambia brevemente hacia derecha
    f2, s2 = monitor.filter_action(np.array([0.2, 0.0]), min_lidar_distance=0.17, distance_to_goal=2.0, raw_lidar=raw_r)

    assert s1 == "EMERGENCY_STOP" and s2 == "EMERGENCY_STOP"
    assert np.sign(f1[1]) == np.sign(f2[1])  # Histéresis mantiene mismo sentido hasta despejar cono frontal


def test_navigator_cli_and_param_coercion():
    from src.inference.policy_navigator_node import _coerce_bool, parse_cli_args

    args, rem = parse_cli_args(["--model", "checkpoints/best_policy_gru.pth", "--cognitive-map", "--ros-args"])
    assert args.model == "checkpoints/best_policy_gru.pth"
    assert args.cognitive_map is True
    assert rem == ["--ros-args"]
    assert _coerce_bool("true", False) is True
    assert _coerce_bool("false", True) is False
    assert _coerce_bool(None, True) is True
