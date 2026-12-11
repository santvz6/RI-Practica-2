"""
Tests unitarios para el módulo de recolección de datos (Fase 1).
"""

import math
import shutil
import tempfile
from pathlib import Path
import numpy as np
import pytest

from src.collector.config import CollectorConfig
from src.collector.lidar_processor import LidarProcessor
from src.collector.transforms import (
    build_observation_vector,
    calculate_relative_goal,
)
from src.collector.dataset_writer import DatasetWriter


def test_lidar_processor_normalization_and_binning():
    cfg = CollectorConfig(num_lidar_bins=36, lidar_min_range=0.1, lidar_max_range=3.0)
    processor = LidarProcessor(cfg)

    # Simular 360 lecturas con inf y nan
    raw = [float("nan")] * 10 + [1.55] * 340 + [float("inf")] * 10
    processed = processor.process(raw)

    assert len(processed) == 36
    assert np.all(processed >= 0.0)
    assert np.all(processed <= 1.0)
    assert not np.any(np.isnan(processed))


def test_lidar_collision_detection():
    cfg = CollectorConfig(collision_threshold=0.20)
    processor = LidarProcessor(cfg)

    safe_scan = [1.0, 2.5, 0.8, 1.2]
    assert not processor.is_collision(safe_scan)

    colliding_scan = [1.0, 0.15, 0.8, 1.2]
    assert processor.is_collision(colliding_scan)


def test_transforms_relative_goal():
    # Robot en origen mirando al frente (+X, yaw=0)
    # Meta a 2m al frente (+X=2, Y=0)
    d, b, d_norm, b_norm = calculate_relative_goal(
        robot_x=0.0, robot_y=0.0, robot_yaw=0.0,
        goal_x=2.0, goal_y=0.0, max_goal_dist=10.0
    )
    assert pytest.approx(d, 0.01) == 2.0
    assert pytest.approx(b, 0.01) == 0.0
    assert pytest.approx(d_norm, 0.01) == 0.2
    assert pytest.approx(b_norm, 0.01) == 0.0

    # Meta a la izquierda (+Y=3) -> bearing debe ser +pi/2 rad
    d, b, d_norm, b_norm = calculate_relative_goal(
        robot_x=0.0, robot_y=0.0, robot_yaw=0.0,
        goal_x=0.0, goal_y=3.0, max_goal_dist=10.0
    )
    assert pytest.approx(d, 0.01) == 3.0
    assert pytest.approx(b, 0.01) == math.pi / 2.0
    assert pytest.approx(b_norm, 0.01) == 0.5


def test_observation_vector_builder():
    lidar = np.ones(36, dtype=np.float32) * 0.5
    obs = build_observation_vector(
        lidar_features=lidar,
        distance_norm=0.3,
        bearing_norm=-0.5,
        linear_vel=0.2,
        angular_vel=0.1,
        include_current_vel=True,
    )

    # 36 (lidar) + 2 (goal) + 2 (vel) = 40
    assert obs.shape == (40,)
    assert obs[36] == pytest.approx(0.3)
    assert obs[37] == pytest.approx(-0.5)


def test_dataset_writer_roundtrip():
    temp_dir = tempfile.mkdtemp()
    try:
        cfg = CollectorConfig(output_dir=temp_dir)
        writer = DatasetWriter(cfg)

        writer.start_episode(1)
        writer.add_step(np.zeros(40), np.array([0.2, 0.0]))
        writer.add_step(np.zeros(40), np.array([0.2, 0.1]))
        # Episodio fallido: no debe sumarse
        writer.end_episode(success=False, reason="COLLISION")
        assert writer.total_samples == 0

        # Episodio exitoso: debe sumarse
        writer.start_episode(2)
        writer.add_step(np.ones(40), np.array([0.25, -0.1]))
        writer.add_step(np.ones(40), np.array([0.25, 0.0]))
        writer.end_episode(success=True, reason="GOAL_REACHED")
        assert writer.total_samples == 2

        # Guardar y cargar
        file_path = writer.save("test_dataset.npz")
        assert Path(file_path).exists()

        loaded = DatasetWriter.load(file_path)
        assert len(loaded["observations"]) == 2
        assert loaded["actions"].shape == (2, 2)
        assert loaded["metadata"]["total_samples"] == 2
        assert loaded["metadata"]["num_successful_episodes"] == 1

        # Verificar compatibilidad con metadatos guardados como dict Python en numpy object array
        dict_npz = Path(temp_dir) / "dict_meta.npz"
        np.savez_compressed(dict_npz, observations=loaded["observations"], actions=loaded["actions"], episode_ids=loaded["episode_ids"], metadata={"planner": "Local DWA"})
        loaded_dict = DatasetWriter.load(str(dict_npz))
        assert loaded_dict["metadata"]["planner"] == "Local DWA"
    finally:
        shutil.rmtree(temp_dir)
