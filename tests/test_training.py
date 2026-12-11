"""
Tests unitarios para el módulo de entrenamiento y modelos neuronales (Fase 2).
"""

import shutil
import tempfile
from pathlib import Path
import numpy as np
import pytest
import torch

from src.training.config import TrainingConfig
from src.training.dataset import DemonstrationDataset, load_and_split_datasets
from src.training.evaluate import evaluate_checkpoint
from src.training.models import Policy1DCNN, PolicyMLP
from src.training.train import train_policy


def test_policy_mlp_forward_and_bounds():
    cfg = TrainingConfig(input_dim=40, max_linear_vel=0.31, max_angular_vel=1.0)
    model = PolicyMLP(cfg)

    # Batch de 8 observaciones
    batch = torch.randn(8, 40)
    out = model(batch)

    assert out.shape == (8, 2)
    v = out[:, 0]
    w = out[:, 1]

    # Comprobar restricciones cinemáticas
    assert torch.all(v >= 0.0)
    assert torch.all(v <= 0.31)
    assert torch.all(w >= -1.0)
    assert torch.all(w <= 1.0)


def test_policy_1dcnn_forward_and_bounds():
    cfg = TrainingConfig(input_dim=40, max_linear_vel=0.31, max_angular_vel=1.0)
    model = Policy1DCNN(cfg, num_lidar_bins=36)

    batch = torch.randn(4, 40)
    out = model(batch)

    assert out.shape == (4, 2)
    v = out[:, 0]
    w = out[:, 1]

    assert torch.all(v >= 0.0)
    assert torch.all(v <= 0.31)
    assert torch.all(w >= -1.0)
    assert torch.all(w <= 1.0)


def test_model_predict_numpy():
    model = PolicyMLP()
    single_obs = np.random.uniform(0.0, 1.0, 40).astype(np.float32)

    pred = model.predict(single_obs)
    assert isinstance(pred, np.ndarray)
    assert pred.shape == (2,)
    assert 0.0 <= pred[0] <= 0.31
    assert -1.0 <= pred[1] <= 1.0


def test_policy_gru_forward_and_memory():
    from src.training.models import PolicyGRU

    cfg = TrainingConfig(input_dim=40, max_linear_vel=0.31, max_angular_vel=1.0)
    model = PolicyGRU(cfg, num_lidar_bins=36, hidden_size=64)

    seq = torch.randn(2, 10, 40)
    out_seq, h = model(seq)
    assert out_seq.shape == (2, 10, 2)
    assert h.shape == (model.gru.num_layers, 2, 64)
    assert torch.all(out_seq[:, :, 0] >= 0.0) and torch.all(out_seq[:, :, 0] <= 0.31)
    assert torch.all(out_seq[:, :, 1] >= -1.0) and torch.all(out_seq[:, :, 1] <= 1.0)

    model.reset_memory()
    o1 = np.random.uniform(0.0, 1.0, 40).astype(np.float32)
    p1 = model.predict(o1)
    assert p1.shape == (2,)
    assert model._hidden is not None
    model.reset_memory()
    assert model._hidden is None


def test_spatial_memory_online_fairness_and_mirror():
    from src.collector.spatial_memory import OnlineSpatialMemory
    from src.training.models import PolicySpatialMapIL

    mem = OnlineSpatialMemory(world_span_m=40.0, grid_res=0.50, ego_size=32, ego_span_m=16.0)
    assert np.all(mem.obstacles == 0.0) and np.all(mem.explored == 0.0)

    # Obstáculo únicamente a la izquierda (+90°, índice ~180 en [-90°, +270°)) a 1.5 m
    raw = np.full(360, 3.5, dtype=np.float32)
    raw[175:185] = 1.5
    mem.update(raw, rx=0.0, ry=0.0, rth=0.0)
    assert np.any(mem.obstacles > 0.0)
    ego_l = mem.extract_egocentric_map(0.0, 0.0, 0.0, gx=3.0, gy=2.0)
    assert ego_l.shape == (4, 32, 32)

    # Comprobar eje exacto de simetría bilateral izquierda-derecha (eje row=-2 -> axis=1 en (4,H,W))
    mem_r = OnlineSpatialMemory(world_span_m=40.0, grid_res=0.50, ego_size=32, ego_span_m=16.0)
    raw_r = np.full(360, 3.5, dtype=np.float32)
    raw_r[0:10] = 1.5  # Lado simétrico (-90°)
    mem_r.update(raw_r, rx=0.0, ry=0.0, rth=0.0)
    ego_r = mem_r.extract_egocentric_map(0.0, 0.0, 0.0, gx=3.0, gy=-2.0)
    # Canal de meta (3) y obstáculos reflejados coinciden bajo flip en eje y (dim=1)
    assert np.allclose(ego_l[3], np.flip(ego_r[3], axis=0), atol=1e-5)

    cfg = TrainingConfig(input_dim=40, max_linear_vel=0.31, max_angular_vel=1.0)
    pol = PolicySpatialMapIL(cfg)
    out = pol(torch.randn(3, 40), torch.rand(3, 4, 32, 32))
    assert out.shape == (3, 2)
    assert torch.all(out[:, 0] >= 0.0) and torch.all(out[:, 0] <= 0.31)
    assert torch.all(out[:, 1] >= -1.0) and torch.all(out[:, 1] <= 1.0)
    pol.reset_memory()
    act = pol.predict_spatial(np.random.rand(40).astype(np.float32), raw, 0.0, 0.0, 0.0, 3.0, 2.0)
    assert act.shape == (2,)
    assert np.any(pol._spatial_mem.obstacles > 0.0)
    pol.reset_memory()
    assert np.all(pol._spatial_mem.obstacles == 0.0)


def test_cognitive_spatial_navigator_zero_prior_map():
    from src.collector.config import CollectorConfig
    from src.collector.lidar_processor import LidarProcessor
    from src.collector.spatial_memory import CognitiveSpatialNavigator

    cfg = TrainingConfig(input_dim=40, max_linear_vel=0.31, max_angular_vel=1.0)
    cnn = Policy1DCNN(cfg)
    col_cfg = CollectorConfig(num_lidar_bins=36)
    nav = CognitiveSpatialNavigator(cnn, col_cfg, LidarProcessor(col_cfg))
    assert not np.any(nav.obstacles)  # Empieza 100% vacío antes del primer scan

    raw = np.full(360, 3.5, dtype=np.float32)
    raw[85:95] = 1.2  # Muro frontal real dentro de 3.5 m
    v, w = nav(raw, rx=0.0, ry=0.0, rth=0.0, gx=5.0, gy=0.0, prev_v=0.0, prev_w=0.0)
    assert 0.0 <= v <= 0.31 and -1.0 <= w <= 1.0
    assert np.any(nav.obstacles)  # Solo registra lo detectado por el láser físico
    nav.reset()
    assert not np.any(nav.obstacles)

    # Un impacto aislado de un solo rayo (ruido LiDAR) no debe fijar un muro falso permanente
    noisy_spike = np.full(360, 3.5, dtype=np.float32)
    noisy_spike[90] = 1.2
    nav(noisy_spike, rx=0.0, ry=0.0, rth=0.0, gx=5.0, gy=0.0, prev_v=0.0, prev_w=0.0)
    assert not np.any(nav.obstacles)


def test_episode_split_no_leakage():
    # 10 episodios con 10 pasos cada uno (100 muestras)
    obs = np.random.randn(100, 40).astype(np.float32)
    acts = np.random.randn(100, 2).astype(np.float32)
    eps = np.repeat(np.arange(10), 10)

    temp_dir = tempfile.mkdtemp()
    try:
        npz_path = Path(temp_dir) / "dummy.npz"
        np.savez(npz_path, observations=obs, actions=acts, episode_ids=eps)

        train_ds, val_ds, test_ds = load_and_split_datasets([npz_path], val_ratio=0.2, test_ratio=0.2)

        train_eps = set(train_ds.episode_ids.numpy())
        val_eps = set(val_ds.episode_ids.numpy())
        test_eps = set(test_ds.episode_ids.numpy())

        # Verificar que no hay solapamiento de episodios entre particiones
        assert len(train_eps.intersection(val_eps)) == 0
        assert len(train_eps.intersection(test_eps)) == 0
        assert len(val_eps.intersection(test_eps)) == 0
    finally:
        shutil.rmtree(temp_dir)


def test_quick_training_and_evaluation():
    temp_dir = tempfile.mkdtemp()
    try:
        # Generar dataset sintético con patrón predecible
        n_samples = 60
        obs = np.ones((n_samples, 40), dtype=np.float32) * 0.5
        acts = np.tile(np.array([0.2, -0.1], dtype=np.float32), (n_samples, 1))
        eps = np.repeat(np.arange(6), 10)

        train_ds = DemonstrationDataset(obs[:40], acts[:40], eps[:40])
        val_ds = DemonstrationDataset(obs[40:50], acts[40:50], eps[40:50])
        test_ds = DemonstrationDataset(obs[50:], acts[50:], eps[50:])

        cfg = TrainingConfig(
            epochs=3,
            batch_size=16,
            learning_rate=0.01,
            checkpoint_dir=temp_dir,
            model_filename="test_policy.pth",
            device="cpu",
        )

        model, history = train_policy(train_ds, val_ds, config=cfg, model_type="mlp")
        ckpt_path = Path(temp_dir) / "test_policy.pth"
        assert ckpt_path.exists()
        assert len(history["train_loss"]) == 3

        # Evaluar
        metrics = evaluate_checkpoint(str(ckpt_path), test_ds, device="cpu")
        assert "mae_v" in metrics
        assert "mae_w" in metrics
        assert metrics["mae_v"] < 0.3
    finally:
        shutil.rmtree(temp_dir)


def test_dataset_mirror_and_causal_dropout():
    from src.training.dataset import MIRROR_LIDAR_INDICES

    obs = np.zeros((1, 40), dtype=np.float32)
    obs[0, :36] = np.linspace(0.1, 0.9, 36)
    obs[0, 36] = 0.4
    obs[0, 37] = 0.5
    obs[0, 38] = 0.25
    obs[0, 39] = -0.35
    acts = np.array([[0.22, 0.45]], dtype=np.float32)
    eps = np.array([1], dtype=np.int32)

    ds_drop = DemonstrationDataset(obs, acts, eps, state_dropout_prob=1.0, mirror_augment=False)
    o_d, a_d = ds_drop[0]
    assert o_d[38].item() == 0.0 and o_d[39].item() == 0.0
    assert a_d[1].item() == pytest.approx(0.45)

    # Verificar transformacion espejo exacta al activarse
    torch.manual_seed(0)
    ds_mir = DemonstrationDataset(obs, acts, eps, state_dropout_prob=0.0, mirror_augment=True)
    saw_mirrored = False
    for _ in range(25):
        o_m, a_m = ds_mir[0]
        if o_m[37].item() < 0.0:
            saw_mirrored = True
            assert np.allclose(o_m[:36].numpy(), obs[0, MIRROR_LIDAR_INDICES])
            assert a_m[1].item() == pytest.approx(-0.45)
            break
    assert saw_mirrored
