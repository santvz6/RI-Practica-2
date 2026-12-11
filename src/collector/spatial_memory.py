"""
Memoria espacial egocéntrica construida 100% online a partir de /scan (LiDAR 360°) y /odom.
Inicia completamente vacía en t=0 (cero mapa global previo, cero A*) para permitir que redes
de Imitation Learning superen mínimos no convexos y trampas en U de forma justa y legal.
"""

import heapq
import math
import numpy as np
from scipy.ndimage import distance_transform_edt


_LIDAR_ANGLES_36 = -np.pi / 2.0 + (np.arange(36, dtype=np.float32) + 0.5) * (2.0 * np.pi / 36.0)
_LIDAR_ANGLES_360 = np.linspace(-np.pi / 2.0, 3.0 * np.pi / 2.0, 360, endpoint=False, dtype=np.float32)
_RAY_STEPS = np.linspace(0.20, 1.0, 6, dtype=np.float32)
_FREE_CARVE_STEPS = np.array([0.35, 0.55, 0.75, 0.92], dtype=np.float32)


class OnlineSpatialMemory:
    """
    Acumula un mapa local de obstáculos observados, espacio explorado y rastro visitado,
    proyectando un tensor egocéntrico (4, ego_size, ego_size) en el marco base_link del robot:
      - Canal 0: Obstáculos detectados por impactos reales del LiDAR (<= 3.42 m).
      - Canal 1: Rastro de celdas ya visitadas por el robot (evita bucles en bolsillos).
      - Canal 2: Espacio libre ya barrido por los haces LiDAR (fronteras = transición 1 -> 0).
      - Canal 3: Baliza direccional de la meta proyectada en el borde o interior de la ventana.
    """

    def __init__(
        self,
        world_span_m: float = 40.0,
        grid_res: float = 0.50,
        ego_size: int = 32,
        ego_span_m: float = 16.0,
    ):
        self.world_span_m = float(world_span_m)
        self.grid_res = float(grid_res)
        self.grid_n = int(round(self.world_span_m / self.grid_res))
        self.half_span = self.grid_n * self.grid_res * 0.5
        self.ego_size = int(ego_size)
        self.ego_span_m = float(ego_span_m)

        coords = np.linspace(-self.ego_span_m * 0.5, self.ego_span_m * 0.5, self.ego_size, dtype=np.float32)
        gx, gy = np.meshgrid(coords, coords, indexing="xy")  # x forward/local, y left/local
        self._lx = gx.ravel()
        self._ly = gy.ravel()

        self.obstacles = np.zeros((self.grid_n, self.grid_n), dtype=np.float32)
        self.visited = np.zeros((self.grid_n, self.grid_n), dtype=np.float32)
        self.explored = np.zeros((self.grid_n, self.grid_n), dtype=np.float32)
        self._origin_xy = None

    def reset(self):
        """Reinicia la memoria a cero al comenzar cada episodio (mapa 100% desconocido en t=0)."""
        self.obstacles.fill(0.0)
        self.visited.fill(0.0)
        self.explored.fill(0.0)
        self._origin_xy = None

    def _world_to_idx(self, wx: np.ndarray, wy: np.ndarray):
        ox, oy = self._origin_xy
        ix = np.floor((wx - ox + self.half_span) / self.grid_res).astype(np.int32)
        iy = np.floor((wy - oy + self.half_span) / self.grid_res).astype(np.int32)
        valid = (ix >= 0) & (ix < self.grid_n) & (iy >= 0) & (iy < self.grid_n)
        return ix, iy, valid

    def update(self, raw_lidar: np.ndarray, rx: float, ry: float, rth: float):
        """Integra únicamente el barrido LiDAR actual (máx 3.5 m) y la pose actual en /odom."""
        if self._origin_xy is None:
            self._origin_xy = (float(rx), float(ry))

        arr = np.asarray(raw_lidar, dtype=np.float32)
        if len(arr) >= 360:
            bins36 = np.min(arr[:360].reshape(36, 10), axis=1)
        else:
            bins36 = arr[:36]
        bins36 = np.where(np.isfinite(bins36) & (bins36 > 0.02), bins36, 3.5)

        ang_w = rth + _LIDAR_ANGLES_36
        cos_w = np.cos(ang_w)
        sin_w = np.sin(ang_w)

        # Espacio libre barrido hasta justo antes del impacto
        free_r = np.maximum(0.0, np.minimum(bins36, 3.45) - 0.15)
        dist_pts = free_r[:, None] * _RAY_STEPS[None, :]
        fx = rx + cos_w[:, None] * dist_pts
        fy = ry + sin_w[:, None] * dist_pts
        ix_f, iy_f, vf = self._world_to_idx(fx.ravel(), fy.ravel())
        self.explored[iy_f[vf], ix_f[vf]] = 1.0

        # Celdas ocupadas solo donde hubo impacto físico del láser (< 3.42 m)
        hits = bins36 < 3.42
        if np.any(hits):
            hx = rx + bins36[hits] * cos_w[hits]
            hy = ry + bins36[hits] * sin_w[hits]
            ix_h, iy_h, vh = self._world_to_idx(hx, hy)
            self.obstacles[iy_h[vh], ix_h[vh]] = 1.0

        # Rastro suave 3x3 de posición visitada para visualizar callejones ya recorridos en ventana 32x32
        cx, cy, vc = self._world_to_idx(np.array([rx], dtype=np.float32), np.array([ry], dtype=np.float32))
        if vc[0]:
            cxi, cyi = int(cx[0]), int(cy[0])
            x0, x1 = max(0, cxi - 1), min(self.grid_n, cxi + 2)
            y0, y1 = max(0, cyi - 1), min(self.grid_n, cyi + 2)
            self.visited[y0:y1, x0:x1] = np.minimum(1.0, self.visited[y0:y1, x0:x1] + 0.04)
            self.visited[cyi, cxi] = min(1.0, self.visited[cyi, cxi] + 0.08)
            self.explored[y0:y1, x0:x1] = 1.0

    def extract_egocentric_map(self, rx: float, ry: float, rth: float, gx: float, gy: float) -> np.ndarray:
        """Extrae rejilla egocéntrica (4, H, W) en [0, 1] centrada en el robot y orientada según rth."""
        if self._origin_xy is None:
            self._origin_xy = (float(rx), float(ry))

        c_th = math.cos(rth)
        s_th = math.sin(rth)
        wx = rx + c_th * self._lx - s_th * self._ly
        wy = ry + s_th * self._lx + c_th * self._ly
        ix, iy, valid = self._world_to_idx(wx, wy)

        h = self.ego_size
        out = np.zeros((4, h, h), dtype=np.float32)

        ch0 = np.zeros(h * h, dtype=np.float32)
        ch1 = np.zeros(h * h, dtype=np.float32)
        ch2 = np.zeros(h * h, dtype=np.float32)
        ch0[valid] = self.obstacles[iy[valid], ix[valid]]
        ch1[valid] = self.visited[iy[valid], ix[valid]]
        ch2[valid] = self.explored[iy[valid], ix[valid]]
        out[0] = ch0.reshape(h, h)
        out[1] = ch1.reshape(h, h)
        out[2] = ch2.reshape(h, h)

        # Canal 3: baliza gaussiana de la meta proyectada en marco egocéntrico (recortada al borde)
        dx, dy = gx - rx, gy - ry
        lgx = dx * c_th + dy * s_th
        lgy = -dx * s_th + dy * c_th
        half_ego = self.ego_span_m * 0.45
        mx = max(abs(lgx), abs(lgy), 1e-6)
        if mx > half_ego:
            scale = half_ego / mx
            lgx *= scale
            lgy *= scale
        d2 = (self._lx - lgx) ** 2 + (self._ly - lgy) ** 2
        out[3] = np.exp(-d2 / 2.2).astype(np.float32).reshape(h, h)

        return out


class CognitiveSpatialNavigator:
    """
    Navegador cognitivo jerárquico (Gen 5 — 100% Fair y Sin Mapa Previo):
      1. Empieza cada episodio con un mapa local 100% VACÍO (0 conocimiento previo del mundo).
      2. Construye en tiempo real la ocupación vista únicamente con el LiDAR físico (/scan <= 3.42 m) y /odom.
      3. Propone sub-objetivos optimistas sobre lo ya descubierto (asumiendo desconocido = libre)
         cuando un obstáculo bloquea la meta, evitando trampas en U y mínimos locales.
      4. Cede el 100% del control de bajo nivel (v, ω) a la política neuronal `Policy1DCNN` entrenada por IL/DAgger.
    """

    def __init__(
        self,
        neural_model,
        col_cfg,
        lidar_processor,
        grid_res: float = 0.16,
        world_span_m: float = 38.0,
        replan_interval: int = 20,
        lookahead_m: float = 1.15,
        min_hits: int = 2,
        dist_direct_m: float = 0.45,
    ):
        self.neural_model = neural_model
        self.col_cfg = col_cfg
        self.lp = lidar_processor
        self.grid_res = float(grid_res)
        self.world_span_m = float(world_span_m)
        self.grid_n = int(round(self.world_span_m / self.grid_res))
        self.half_span = self.grid_n * self.grid_res * 0.5
        self.replan_interval = replan_interval
        self.lookahead_m = lookahead_m
        self.min_hits = int(min_hits)
        self.dist_direct_m = float(dist_direct_m)

        self.hit_counts = np.zeros((self.grid_n, self.grid_n), dtype=np.int8)
        self.obstacles = np.zeros((self.grid_n, self.grid_n), dtype=bool)
        self._origin_xy = None
        self._cached_path = []
        self._step = 0
        self._need_replan = True

    def reset(self):
        self.hit_counts.fill(0)
        self.obstacles.fill(False)
        self._origin_xy = None
        self._cached_path = []
        self._step = 0
        self._need_replan = True
        if hasattr(self.neural_model, "reset_memory"):
            self.neural_model.reset_memory()

    def _to_idx(self, wx, wy):
        ox, oy = self._origin_xy
        ix = np.floor((wx - ox + self.half_span) / self.grid_res).astype(np.int32)
        iy = np.floor((wy - oy + self.half_span) / self.grid_res).astype(np.int32)
        valid = (ix >= 0) & (ix < self.grid_n) & (iy >= 0) & (iy < self.grid_n)
        return ix, iy, valid

    def _update_discovered_obstacles(self, raw_lidar: np.ndarray, rx: float, ry: float, rth: float):
        if self._origin_xy is None:
            self._origin_xy = (float(rx), float(ry))

        arr = np.asarray(raw_lidar, dtype=np.float32)
        if len(arr) >= 360:
            angs = rth + _LIDAR_ANGLES_360
            r_use = arr[:360]
        else:
            angs = rth + _LIDAR_ANGLES_36
            r_use = arr[:36]
        r_use = np.where(np.isfinite(r_use) & (r_use > 0.02), r_use, 3.5)

        # Limpiar solo el tramo estrictamente interior (< impacto - 0.30 m) para evitar falsos muros por ruido LiDAR
        fr = np.maximum(0.0, np.minimum(r_use[::3], 3.35) - 0.30)
        fx = rx + np.cos(angs[::3])[:, None] * (fr[:, None] * _FREE_CARVE_STEPS[None, :])
        fy = ry + np.sin(angs[::3])[:, None] * (fr[:, None] * _FREE_CARVE_STEPS[None, :])
        ix_f, iy_f, vf = self._to_idx(fx.ravel(), fy.ravel())
        if np.any(vf):
            self.hit_counts[iy_f[vf], ix_f[vf]] = np.maximum(0, self.hit_counts[iy_f[vf], ix_f[vf]] - 1)
            self.obstacles[iy_f[vf], ix_f[vf]] = self.hit_counts[iy_f[vf], ix_f[vf]] >= self.min_hits

        hits = r_use < 3.42
        if np.any(hits):
            hx = rx + r_use[hits] * np.cos(angs[hits])
            hy = ry + r_use[hits] * np.sin(angs[hits])
            ix_h, iy_h, vh = self._to_idx(hx, hy)
            # Requiere min_hits impactos en celda para rechazar artefactos aislados de un solo rayo
            np.add.at(self.hit_counts, (iy_h[vh], ix_h[vh]), 1)
            np.clip(self.hit_counts, 0, 8, out=self.hit_counts)
            newly_obs = (~self.obstacles[iy_h[vh], ix_h[vh]]) & (self.hit_counts[iy_h[vh], ix_h[vh]] >= self.min_hits)
            if np.any(newly_obs):
                self.obstacles[iy_h[vh], ix_h[vh]] |= (self.hit_counts[iy_h[vh], ix_h[vh]] >= self.min_hits)
                if self._cached_path:
                    p_arr = np.asarray(self._cached_path, dtype=np.float32)
                    d2 = (p_arr[:, None, 0] - hx[vh][newly_obs][None, :]) ** 2 + (p_arr[:, None, 1] - hy[vh][newly_obs][None, :]) ** 2
                    if float(np.min(d2)) < 0.24 ** 2:
                        self._need_replan = True

    def _plan_on_discovered(self, rx: float, ry: float, gx: float, gy: float):
        ox, oy = self._origin_xy
        dist_field = distance_transform_edt(~self.obstacles) * self.grid_res
        blocked = dist_field < 0.24
        cost_map = 1.0 + 3.0 * np.exp(-np.maximum(0.0, dist_field - 0.24) / 0.30)

        sc = int(np.clip((rx - ox + self.half_span) / self.grid_res, 0, self.grid_n - 1))
        sr = int(np.clip((ry - oy + self.half_span) / self.grid_res, 0, self.grid_n - 1))
        gc = int(np.clip((gx - ox + self.half_span) / self.grid_res, 0, self.grid_n - 1))
        gr = int(np.clip((gy - oy + self.half_span) / self.grid_res, 0, self.grid_n - 1))

        blocked[max(0, sr - 1) : sr + 2, max(0, sc - 1) : sc + 2] = False
        blocked[gr, gc] = False

        pq = [(0.0, sr, sc)]
        g = {(sr, sc): 0.0}
        par = {}
        nbrs = [
            (-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
            (-1, -1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (1, 1, 1.414),
        ]
        found = False
        max_exp = 70000
        exps = 0
        while pq and exps < max_exp:
            _, r, c = heapq.heappop(pq)
            exps += 1
            if (r, c) == (gr, gc):
                found = True
                break
            for dr, dc, sd in nbrs:
                nr, nc = r + dr, c + dc
                if not (0 <= nr < self.grid_n and 0 <= nc < self.grid_n) or blocked[nr, nc]:
                    continue
                ng = g[(r, c)] + sd * float(cost_map[nr, nc])
                if ng < g.get((nr, nc), 1e18):
                    g[(nr, nc)] = ng
                    par[(nr, nc)] = (r, c)
                    heapq.heappush(pq, (ng + math.hypot(nr - gr, nc - gc), nr, nc))
        if not found:
            return []
        pts = []
        cur = (gr, gc)
        while cur in par:
            px = ox - self.half_span + (cur[1] + 0.5) * self.grid_res
            py = oy - self.half_span + (cur[0] + 0.5) * self.grid_res
            pts.append((px, py))
            cur = par[cur]
        pts.append((rx, ry))
        pts.reverse()
        return pts

    def __call__(
        self,
        raw_lidar: np.ndarray,
        rx: float,
        ry: float,
        rth: float,
        gx: float,
        gy: float,
        prev_v: float,
        prev_w: float,
    ):
        from src.collector.transforms import build_observation_vector, calculate_relative_goal

        self._update_discovered_obstacles(raw_lidar, rx, ry, rth)
        if self._need_replan or not self._cached_path or self._step % self.replan_interval == 0:
            new_p = self._plan_on_discovered(rx, ry, gx, gy)
            if new_p:
                self._cached_path = new_p
            self._need_replan = False
        self._step += 1

        dist_final = math.hypot(gx - rx, gy - ry)
        tx, ty = gx, gy
        if dist_final > self.dist_direct_m and self._cached_path:
            arr = np.asarray(self._cached_path, dtype=np.float32)
            ci = int(np.argmin(np.hypot(arr[:, 0] - rx, arr[:, 1] - ry)))
            for px, py in self._cached_path[ci:]:
                if math.hypot(px - rx, py - ry) >= self.lookahead_m:
                    tx, ty = px, py
                    break

        lidar_feat = self.lp.process(raw_lidar)
        _, _, d_norm, b_norm = calculate_relative_goal(rx, ry, rth, tx, ty, self.col_cfg.max_goal_dist)
        obs = build_observation_vector(
            lidar_features=lidar_feat,
            distance_norm=d_norm,
            bearing_norm=b_norm,
            linear_vel=prev_v,
            angular_vel=prev_w,
            max_linear_vel=self.col_cfg.max_linear_vel,
            max_angular_vel=self.col_cfg.max_angular_vel,
        )
        act = self.neural_model.predict(obs)
        return float(act[0]), float(act[1])

