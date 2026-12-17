"""Synthetic drops and Monte-Carlo validation of the filter."""
import numpy as np
from . import config as c, ukf
from .physics import rk4, drag_acc, chute_diameter

def drop(seed=0, alt=120.0, dt=0.02):
    rng = np.random.default_rng(seed)
    wind = rng.uniform(-3, 3, 2)
    k_open = c.G / c.TARGET_SPEED**2 * rng.uniform(0.8, 1.2)
    p, v, t, rows = np.array([0, 0, alt]), np.zeros(3), 0.0, []
    while p[2] > 0:
        k = 0.01 + (k_open - 0.01) * min(t/1.0, 1.0)     # 1 s inflation
        p, v = rk4(p, v, wind, k, dt); t += dt
        row = dict(t=t, p=p.copy(), v=v.copy(), wind=wind, k=k,
                   baro=p[2] + rng.normal(0, .4),
                   acc=np.linalg.norm(drag_acc(v, wind, k)) + rng.normal(0, 1.0))
        if len(rows) % 10 == 0:                           # 5 Hz GPS
            row["gps"] = np.r_[p[:2] + rng.normal(0, 2, 2), v[:2] + rng.normal(0, .25, 2)]
        rows.append(row)
    return rows

def run_filter(rows, use_gps=True):
    f = ukf.make_filter(rows[0]["baro"]); t = 0.0; hist = []
    for r in rows:
        f.predict(r["t"] - t); t = r["t"]
        f.update([r["baro"]], ukf.h_baro, ukf.R_BARO)
        f.update([r["acc"]], ukf.h_accel, ukf.R_ACC)
        if use_gps and "gps" in r:
            f.update(r["gps"], ukf.h_gps, ukf.R_GPS)
        hist.append((f.x.copy(), np.sqrt(np.diag(f.P))))
    return hist

def monte_carlo(n=30, use_gps=True):
    ek, ew, cover = [], [], []
    for seed in range(n):
        rows = drop(seed); x, s = run_filter(rows, use_gps)[-1]; r = rows[-1]
        ek.append(abs(np.exp(x[8]) / r["k"] - 1))
        ew.append(np.linalg.norm(x[6:8] - r["wind"]))
        cover.extend(np.abs(x[6:8] - r["wind"]) < 2*s[6:8])
    return dict(k_rel_err=float(np.median(ek)), wind_err=float(np.median(ew)),
                wind_2sigma_coverage=float(np.mean(cover)))

if __name__ == "__main__":
    print(f"Chute diameter for {c.TARGET_SPEED} m/s: {chute_diameter():.2f} m")
    print("With GPS   :", monte_carlo(use_gps=True))
    print("Without GPS:", monte_carlo(use_gps=False))
