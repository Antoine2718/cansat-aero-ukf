"""Run the UKF on a flight log. Usage: python -m tools.analyze logs/flight_X.csv"""
import sys
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from cansat.simulate import run_filter

df = pd.read_csv(sys.argv[1])
df = df[df.state == "DESCENT"].dropna(subset=["alt", "ax"]).reset_index(drop=True)
lat0 = lon0 = last = None
rows, t0 = [], df.t.iloc[0] - 0.02
for r in df.itertuples():
    row = dict(t=r.t - t0, baro=r.alt, acc=float(np.linalg.norm([r.ax, r.ay, r.az])))
    if pd.notna(r.lat) and pd.notna(r.speed) and r.gps_t != last:
        if lat0 is None:
            lat0, lon0 = r.lat, r.lon
        last, a = r.gps_t, np.radians(r.course)
        row["gps"] = np.array([(r.lon - lon0) * 111320 * np.cos(np.radians(lat0)),
                               (r.lat - lat0) * 111320,
                               r.speed * np.sin(a), r.speed * np.cos(a)])
    rows.append(row)
hist = run_filter(rows)
x = np.array([h[0] for h in hist]); s = np.array([h[1] for h in hist])
t = [r["t"] for r in rows]
fig, axes = plt.subplots(4, 1, figsize=(8, 10), sharex=True)
for ax, i, name in zip(axes, (2, 6, 7, 8), ("altitude [m]", "wind E", "wind N", "ln k")):
    ax.plot(t, x[:, i]); ax.fill_between(t, x[:, i]-2*s[:, i], x[:, i]+2*s[:, i], alpha=.25)
    ax.set_ylabel(name)
plt.savefig("analysis.png", dpi=150)
