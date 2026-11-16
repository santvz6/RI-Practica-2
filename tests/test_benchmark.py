"""
Tests unitarios para el generador de mundos y métricas de benchmarking (Fase 4).
"""

import math
import shutil
import tempfile
from pathlib import Path
import pytest

from src.benchmark.metrics import BenchmarkSummary, EpisodeResult, generate_comparative_table
from src.benchmark.world_generator import WorldGenerator
from src.benchmark.evaluator import run_benchmark


def test_world_generator_sdf_structure():
    gen = WorldGenerator(
        world_size=(6.0, 6.0),
        num_obstacles=6,
        robot_safe_radius=1.2,
        seed=10,
    )
    obstacles = gen.generate_obstacles()

    assert len(obstacles) == 6
    # Verificar que ningún obstáculo está en la zona de inicio del robot
    for ox, oy, _, _ in obstacles:
        dist_from_origin = math.hypot(ox, oy)
        assert dist_from_origin >= 1.2

    sdf_str = gen.build_sdf(obstacles, world_name="test_world")
    assert "<sdf version=\"1.9\">" in sdf_str
    assert "<world name=\"test_world\">" in sdf_str
    assert "obstacle_00_" in sdf_str
    assert "ground_plane" in sdf_str


def test_metrics_calculation():
    ep1 = EpisodeResult(
        episode_id=1,
        controller_name="TestPolicy",
        success=True,
        collision=False,
        timeout=False,
        time_sec=10.0,
        path_length_m=2.5,
        optimal_distance_m=2.0,
        min_clearance_m=0.35,
        mean_inference_latency_ms=1.5,
    )
    assert ep1.path_efficiency == pytest.approx(0.8)

    ep2 = EpisodeResult(
        episode_id=2,
        controller_name="TestPolicy",
        success=False,
        collision=True,
        timeout=False,
        time_sec=5.0,
        path_length_m=1.0,
        optimal_distance_m=2.0,
        min_clearance_m=0.10,
        mean_inference_latency_ms=1.4,
    )

    summary = BenchmarkSummary.compute("TestPolicy", [ep1, ep2])
    assert summary.total_episodes == 2
    assert summary.success_rate_pct == 50.0
    assert summary.collision_rate_pct == 50.0
    assert summary.mean_navigation_time_sec == pytest.approx(10.0)  # Sobre exitosos
    assert summary.mean_latency_ms == pytest.approx(1.45)

    table = generate_comparative_table([summary])
    assert "| **TestPolicy** |" in table
    assert "50.0%" in table


def test_run_benchmark_execution():
    temp_dir = tempfile.mkdtemp()
    try:
        report_path = Path(temp_dir) / "test_report.md"
        world_path = Path(temp_dir) / "test_world.sdf"

        report_content = run_benchmark(
            episodes=3,
            world_path=str(world_path),
            output_report=str(report_path),
        )

        assert report_path.exists()
        assert "Reporte de Benchmarking" in report_content
        assert world_path.exists()
    finally:
        shutil.rmtree(temp_dir)
