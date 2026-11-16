"""
Módulo de benchmarking y evaluación cuantitativa en escenarios inéditos (Robótica Inteligente - P2).
"""

from .metrics import BenchmarkSummary, EpisodeResult, generate_comparative_table
from .world_generator import WorldGenerator
from .evaluator import run_benchmark

__all__ = [
    'BenchmarkSummary',
    'EpisodeResult',
    'generate_comparative_table',
    'WorldGenerator',
    'run_benchmark',
]
