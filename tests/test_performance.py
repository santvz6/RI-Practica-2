"""
Tests de rendimiento cuantitativo en bucle cerrado real para las 5 generaciones neuronales (Sin mapa previo):
  - PolicyMLP (Gen 1)
  - Policy1DCNN (Gen 2)
  - PolicyGRU (Gen 3)
  - PolicySpatialMapIL (Gen 4)
  - CognitiveSpatialNavigator + Policy1DCNN (Gen 5: resuelve trampas en U y los 4 escenarios complejos 18×14 m)
"""

from pathlib import Path

from scripts.reporting.perf_benchmark import evaluate_full_performance

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_performance_cnn_closed_loop():
    ckpt = PROJECT_ROOT / "checkpoints" / "best_policy_cnn.pth"
    assert ckpt.exists(), "Falta checkpoints/best_policy_cnn.pth"
    res = evaluate_full_performance(ckpt, "cnn")
    u, e = res["unseen_world"], res["extra_unseen"]

    assert u["collision_count"] == 0, f"CNN tuvo colisiones en unseen: {u}"
    assert u["success_rate_pct"] >= 95.0, f"CNN bajo rendimiento en unseen: {u['success_rate_pct']}%"
    assert e["collision_count"] == 0, f"CNN tuvo colisiones en semillas extra: {e}"
    assert e["success_rate_pct"] >= 95.0, f"CNN bajo rendimiento en extra OOD: {e['success_rate_pct']}%"
    assert u["mean_latency_ms"] <= 2.5, f"Latencia CPU demasiado alta: {u['mean_latency_ms']} ms"


def test_performance_mlp_closed_loop():
    ckpt = PROJECT_ROOT / "checkpoints" / "best_policy_mlp.pth"
    assert ckpt.exists(), "Falta checkpoints/best_policy_mlp.pth"
    res = evaluate_full_performance(ckpt, "mlp")
    u, e = res["unseen_world"], res["extra_unseen"]

    assert u["collision_count"] == 0, f"MLP tuvo colisiones en unseen: {u}"
    assert u["success_rate_pct"] >= 85.0, f"MLP bajo rendimiento en unseen: {u['success_rate_pct']}%"
    assert e["collision_count"] == 0, f"MLP tuvo colisiones en semillas extra: {e}"
    assert e["success_rate_pct"] >= 90.0, f"MLP bajo rendimiento en extra OOD: {e['success_rate_pct']}%"
    assert u["mean_latency_ms"] <= 2.5, f"Latencia CPU demasiado alta: {u['mean_latency_ms']} ms"


def test_performance_gru_closed_loop():
    ckpt = PROJECT_ROOT / "checkpoints" / "best_policy_gru.pth"
    assert ckpt.exists(), "Falta checkpoints/best_policy_gru.pth"
    res = evaluate_full_performance(ckpt, "gru")
    u, e = res["unseen_world"], res["extra_unseen"]

    assert u["collision_count"] == 0, f"GRU tuvo colisiones en unseen: {u}"
    assert u["success_rate_pct"] >= 85.0, f"GRU bajo rendimiento en unseen: {u['success_rate_pct']}%"
    assert e["collision_count"] == 0, f"GRU tuvo colisiones en semillas extra: {e}"
    assert e["success_rate_pct"] >= 85.0, f"GRU bajo rendimiento en extra OOD: {e['success_rate_pct']}%"
    assert u["mean_latency_ms"] <= 2.5, f"Latencia CPU demasiado alta: {u['mean_latency_ms']} ms"


def test_performance_cognitive_cnn_solves_complex_worlds():
    ckpt = PROJECT_ROOT / "checkpoints" / "best_policy_cnn.pth"
    assert ckpt.exists(), "Falta checkpoints/best_policy_cnn.pth"
    res = evaluate_full_performance(ckpt, "cognitive_cnn")
    u, e, cw = res["unseen_world"], res["extra_unseen"], res["complex_worlds"]

    assert u["collision_count"] == 0, f"CognitiveCNN tuvo colisiones en unseen: {u}"
    assert u["success_rate_pct"] >= 95.0, f"CognitiveCNN bajo rendimiento en unseen: {u['success_rate_pct']}%"
    assert e["collision_count"] == 0, f"CognitiveCNN tuvo colisiones en semillas extra: {e}"
    assert e["success_rate_pct"] >= 90.0, f"CognitiveCNN bajo rendimiento en extra OOD: {e['success_rate_pct']}%"
    assert u["mean_latency_ms"] <= 2.5, f"Latencia CPU demasiado alta: {u['mean_latency_ms']} ms"
    for world_key in ("warehouse_u_traps", "asteroid_slalom", "extreme_gauntlet", "spiral_labyrinth"):
        assert cw[world_key]["outcome"] == "SUCCESS", f"CognitiveCNN falló en {world_key}: {cw[world_key]}"
