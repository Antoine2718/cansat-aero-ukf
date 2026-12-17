"""Flight software: ARMED -> DESCENT -> LANDED. Never controls the ejection."""
import csv, logging, os, subprocess, time
from collections import deque
from . import config as c, sensors, telemetry

FIELDS = ["t", "state", "pressure", "temp", "alt", "ax", "ay", "az", "gx", "gy", "gz",
          "lat", "lon", "sats", "speed", "course", "gps_t"]

class StateMachine:
    def __init__(self):
        self.state, self.t0, self.hist = "ARMED", None, deque()
    def step(self, t, released, alt):
        if self.state == "ARMED" and released:
            self.state, self.t0 = "DESCENT", t
        elif self.state == "DESCENT":
            self.hist.append((t, alt))
            while t - self.hist[0][0] > 5:
                self.hist.popleft()
            alts = [a for _, a in self.hist]
            if t - self.t0 > 10 and t - self.hist[0][0] > 4 and max(alts) - min(alts) < 1.5:
                self.state = "LANDED"
        return self.state

def safe(sensor, errors):
    """A dead sensor must never stop the logger."""
    try:
        return sensor.read() if sensor else {}
    except Exception as e:
        errors[type(sensor).__name__] = str(e)
        return {}

def init(cls):
    try:
        return cls()
    except Exception:
        logging.exception("init failed: %s", cls.__name__)
        return None

def main():
    from gpiozero import Button
    import serial
    os.makedirs(c.LOG_DIR, exist_ok=True)
    logging.basicConfig(filename=f"{c.LOG_DIR}/events.log", level=logging.INFO,
                        format="%(asctime)s %(message)s")
    release = Button(c.PIN_RELEASE, pull_up=True, bounce_time=0.05)
    devs = [init(sensors.Baro), init(sensors.Imu), init(sensors.Gps)]
    radio, sm, errors = None, StateMachine(), {}
    try:                                   # 45 min of video, independent process
        subprocess.Popen(["rpicam-vid", "-n", "-t", "2700000", "--width", "1280",
                          "--height", "720", "-o", f"{c.LOG_DIR}/video_{int(time.time())}.h264"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except OSError:
        logging.exception("camera unavailable")
    path = f"{c.LOG_DIR}/flight_{int(time.time())}.csv"
    with open(path, "w", newline="") as fh:
        out = csv.DictWriter(fh, FIELDS, extrasaction="ignore"); out.writeheader()
        next_tick, last_tx, last_sync = time.monotonic(), 0, 0
        while True:
            t = time.monotonic()
            row = {"t": round(t, 4)}
            for d in devs:
                row.update(safe(d, errors))
            before = sm.state
            row["state"] = sm.step(t, not release.is_pressed, row.get("alt", 0.0))
            if before != row["state"]:
                logging.info("%s -> %s errors=%s", before, row["state"], errors)
                if before == "ARMED":
                    subprocess.run(["sync"])
            out.writerow(row)
            # Radio silence until release (REQ 4)
            if sm.state != "ARMED" and t - last_tx >= 1 / c.TELEMETRY_HZ:
                last_tx = t
                try:
                    radio = radio or serial.Serial(c.LORA_PORT, c.LORA_BAUD, write_timeout=0.1)
                    radio.write(telemetry.encode({k: row.get(k) for k in
                                ("t", "state", "alt", "temp", "lat", "lon")}))
                except Exception:
                    radio = None
            if t - last_sync > 1:
                last_sync = t; fh.flush(); os.fsync(fh.fileno())
            next_tick = max(next_tick + 1 / c.SAMPLE_HZ, time.monotonic())
            time.sleep(max(0, next_tick - time.monotonic()))

if __name__ == "__main__":
    main()
