"""Point-mass descent: dv/dt = g - k |v - w| (v - w), with k = rho*Cd*S/(2m)."""
import numpy as np
from . import config as c

G_VEC = np.array([0.0, 0.0, -c.G])

def chute_diameter(mass=c.MASS, speed=c.TARGET_SPEED, cd=c.CHUTE_CD, rho=c.RHO):
    area = 2 * mass * c.G / (rho * cd * speed**2)
    return float(np.sqrt(4 * area / np.pi))

def drag_acc(v, w_xy, k):
    rel = v - np.array([w_xy[0], w_xy[1], 0.0])
    return -k * np.linalg.norm(rel) * rel

def rk4(p, v, w, k, dt):
    f = lambda u: G_VEC + drag_acc(u, w, k)
    a1 = f(v); v2 = v + dt/2*a1
    a2 = f(v2); v3 = v + dt/2*a2
    a3 = f(v3); v4 = v + dt*a3
    a4 = f(v4)
    return p + dt/6*(v + 2*v2 + 2*v3 + v4), v + dt/6*(a1 + 2*a2 + 2*a3 + a4)
