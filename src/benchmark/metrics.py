"""
Definición y cálculo de métricas cuantitativas para el benchmarking de navegación.
"""

from dataclasses import asdict, dataclass
from typing import Dict, List, Optional
import numpy as np


@dataclass
class EpisodeResult:
    """Registro de métricas para un episodio individual de navegación."""

    episode_id: int
    controller_name: str
    success: bool
    collision: bool
    timeout: bool
    time_sec: float
    path_length_m: float
    optimal_distance_m: float
    min_clearance_m: float
    mean_inference_latency_ms: float = 0.0

    @property
    def path_efficiency(self) -> float:
        """Razón entre distancia euclídea óptima y distancia real (1.0 = línea recta)."""
        if self.path_length_m <= 0:
            return 0.0
        return float(min(1.0, self.optimal_distance_m / self.path_length_m))


@dataclass
class BenchmarkSummary:
    """Resumen estadístico agregado para un controlador tras M episodios."""

    controller_name: str
    total_episodes: int
    success_rate_pct: float
    collision_rate_pct: float
    timeout_rate_pct: float
    mean_navigation_time_sec: float
    mean_path_length_m: float
    mean_path_efficiency: float
    mean_min_clearance_m: float
    mean_latency_ms: float

    @classmethod
    def compute(cls, controller_name: str, results: List[EpisodeResult]) -> "BenchmarkSummary":
        if not results:
            return cls(
                controller_name=controller_name,
                total_episodes=0,
                success_rate_pct=0.0,
                collision_rate_pct=0.0,
                timeout_rate_pct=0.0,
                mean_navigation_time_sec=0.0,
                mean_path_length_m=0.0,
                mean_path_efficiency=0.0,
                mean_min_clearance_m=0.0,
                mean_latency_ms=0.0,
            )

        total = len(results)
        successes = [r for r in results if r.success]
        collisions = [r for r in results if r.collision]
        timeouts = [r for r in results if r.timeout]

        succ_rate = (len(successes) / total) * 100.0
        coll_rate = (len(collisions) / total) * 100.0
        time_rate = (len(timeouts) / total) * 100.0

        # Métricas calculadas sobre trayectorias completadas con éxito
        eval_set = successes if successes else results
        mean_time = float(np.mean([r.time_sec for r in eval_set]))
        mean_length = float(np.mean([r.path_length_m for r in eval_set]))
        mean_eff = float(np.mean([r.path_efficiency for r in eval_set]))
        mean_clearance = float(np.mean([r.min_clearance_m for r in results]))
        mean_lat = float(np.mean([r.mean_inference_latency_ms for r in results]))

        return cls(
            controller_name=controller_name,
            total_episodes=total,
            success_rate_pct=succ_rate,
            collision_rate_pct=coll_rate,
            timeout_rate_pct=time_rate,
            mean_navigation_time_sec=mean_time,
            mean_path_length_m=mean_length,
            mean_path_efficiency=mean_eff,
            mean_min_clearance_m=mean_clearance,
            mean_latency_ms=mean_lat,
        )

    def to_markdown_row(self) -> str:
        return (
            f"| **{self.controller_name}** | {self.success_rate_pct:.1f}% | "
            f"{self.collision_rate_pct:.1f}% | {self.mean_navigation_time_sec:.2f} s | "
            f"{self.mean_path_length_m:.2f} m | {self.mean_path_efficiency:.2f} | "
            f"{self.mean_min_clearance_m:.3f} m | {self.mean_latency_ms:.2f} ms |"
        )


def generate_comparative_table(summaries: List[BenchmarkSummary]) -> str:
    """Genera una tabla Markdown comparativa lista para la memoria técnica."""
    md = [
        "| Controlador | Tasa de Éxito | Tasa de Colisión | Tiempo Medio | Longitud Media | Eficiencia Ruta | Clearance Mín | Latencia |",
        "|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|",
    ]
    for s in summaries:
        md.append(s.to_markdown_row())
    return "\n".join(md)
