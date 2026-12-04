"""
Tests de rendimiento cuantitativo en bucle cerrado real para los modelos neuronales (Sin A*).
Verifican tasa de éxito en mundos inéditos OOD, cero colisiones, latencia CPU y exploración en U-traps.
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
    utrap_len = res["complex_worlds"]["warehouse_u_traps"]["path_length_m"]
    assert utrap_len >= 20.0, f"GRU quedó bloqueado en la trampa en U sin explorar salida ({utrap_len} m)"
