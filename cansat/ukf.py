"""Unscented Kalman filter. State: [p(3), v(3), wind_xy(2), ln k]."""
import numpy as np
from .physics import rk4, drag_acc

N = 9

class UKF:
    def __init__(self, x0, P0, alpha=0.5, beta=2.0, kappa=0.0):
        self.x, self.P = np.array(x0, float), np.array(P0, float)
        lam = alpha**2 * (N + kappa) - N
        self.c = N + lam
        self.wm = np.full(2*N+1, 0.5/self.c); self.wc = self.wm.copy()
        self.wm[0] = lam/self.c
        self.wc[0] = lam/self.c + 1 - alpha**2 + beta

    def _sigma(self):
        S = np.linalg.cholesky(self.c * (self.P + 1e-9*np.eye(N)))
        return np.vstack([self.x, self.x + S.T, self.x - S.T])

    def predict(self, dt):
        out = []
        for s in self._sigma():
            p, v = rk4(s[:3], s[3:6], s[6:8], np.exp(s[8]), dt)
            out.append(np.r_[p, v, s[6:]])
        out = np.array(out)
        self.x = self.wm @ out
        d = out - self.x
        # process noise: acceleration (pendulum), wind gusts, chute opening
        q = np.r_[[0.01]*3, [0.5]*3, [0.2]*2, [0.3]]
        self.P = (self.wc * d.T) @ d + np.diag(q) * dt

    def update(self, z, h, R):
        sig = self._sigma()
        Z = np.array([h(s) for s in sig])
        zm = self.wm @ Z
        dz, dx = Z - zm, sig - self.x
        S = (self.wc * dz.T) @ dz + R
        K = np.linalg.solve(S, ((self.wc * dx.T) @ dz).T).T
        self.x = self.x + K @ (np.asarray(z) - zm)
        P = self.P - K @ S @ K.T
        self.P = (P + P.T) / 2

# Measurement models
def h_baro(s):  return np.array([s[2]])
def h_gps(s):   return np.r_[s[:2], s[3:5]]
def h_accel(s):
    """Norm of specific force = drag per unit mass: no attitude estimate needed."""
    return np.array([np.linalg.norm(drag_acc(s[3:6], s[6:8], np.exp(s[8])))])

def make_filter(alt0):
    x0 = [0, 0, alt0, 0, 0, 0, 0, 0, np.log(0.2)]
    P0 = np.diag([9, 9, 1, .5, .5, .5, 9, 9, 1.0])
    return UKF(x0, P0)

R_BARO = np.diag([0.5**2])
R_GPS = np.diag([2.5**2, 2.5**2, 0.3**2, 0.3**2])
R_ACC = np.diag([1.5**2])
