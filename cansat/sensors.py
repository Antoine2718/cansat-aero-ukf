"""Hardware drivers. Imports are local so the rest runs on any computer."""
import threading, time
from . import config as c

class Baro:
    def __init__(self):
        import board, adafruit_bmp3xx
        self.d = adafruit_bmp3xx.BMP3XX_I2C(board.I2C())
        self.d.pressure_oversampling = 8
        self.p0 = sum(self.d.pressure for _ in range(50)) / 50
    def read(self):
        p, T = self.d.pressure, self.d.temperature
        alt = 44330 * (1 - (p / self.p0) ** 0.1903)     # relative to start point
        return dict(pressure=p, temp=T, alt=alt)

class Imu:
    def __init__(self):
        import board
        from adafruit_lsm6ds.lsm6dsox import LSM6DSOX
        from adafruit_lsm6ds import AccelRange
        self.d = LSM6DSOX(board.I2C()); self.d.accelerometer_range = AccelRange.RANGE_16G
    def read(self):
        a, g = self.d.acceleration, self.d.gyro
        return dict(ax=a[0], ay=a[1], az=a[2], gx=g[0], gy=g[1], gz=g[2])

class Gps:
    """Background thread; keeps the latest fix."""
    def __init__(self):
        import serial
        self.port = serial.Serial(c.GPS_PORT, c.GPS_BAUD, timeout=1)
        self.data, self.lock = {}, threading.Lock()
        threading.Thread(target=self._loop, daemon=True).start()
    def _loop(self):
        import pynmea2
        while True:
            try:
                m = pynmea2.parse(self.port.readline().decode("ascii", "ignore").strip())
                new = {}
                if m.sentence_type == "GGA" and m.gps_qual:
                    new = dict(lat=m.latitude, lon=m.longitude, sats=int(m.num_sats))
                elif m.sentence_type == "RMC" and m.status == "A":
                    new = dict(speed=float(m.spd_over_grnd or 0) * 0.514444,
                               course=float(m.true_course or 0))
                if new:
                    with self.lock:
                        self.data.update(new, gps_t=time.monotonic())
            except Exception:
                time.sleep(0.05)
    def read(self):
        with self.lock:
            return dict(self.data)
