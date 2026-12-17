# CanSat: in-flight identification of descent dynamics

**Question:** from 10–20 s of noisy data, what can we really learn about a parachute's drag and the wind?

Status: Currently I have only tested the software in simulation. CAD solids are valid.

[![Interactive 3D Viewer](docs/preview_3d.gif)](https://antoine2718.github.io/CanSat/)
**[Launch the interactive 3D CanSat viewer](https://antoine2718.github.io/CanSat/)**

## 1. Model and estimator
`dv/dt = g - k |v - w| (v - w)`, with `k = rho Cd S / (2 m)`

An Unscented Kalman Filter estimates position, velocity, horizontal wind `w` and `ln k` (which keeps `k` positive).
The accelerometer is used through its norm, `|f| = k |v - w|^2`, so no attitude estimate is required.

### Simulated results (30 random drops, median errors)
| Case | error on k | wind error | 
|---|---|---|
| with GPS | ~4 % | ~0.14 m/s |
| without GPS | ~4 % | ~2.4 m/s |

Drag is identifiable without GPS; wind essentially is not. Caveats: the simulator shares the filter's model
(an "inverse crime"), GPS errors are white noise (real ones are correlated) and there is no pendulum motion.
Real performance will be worse. The 2-sigma wind coverage of 100 % shows the covariance is conservative.

## 2. Repository
```
cansat/   config, physics, ukf, simulate, sensors, telemetry, flight
tools/    ground_station.py, analyze.py
cad/      cansat_parts.py (build123d)
tests/    pytest suite
```

## 3. Hardware
| Part | Suggestion | Link |
|---|---|---|
| Computer | Raspberry Pi Zero 2 W | – |
| Barometer | BMP390 | I2C |
| IMU | LSM6DSOX | I2C |
| GPS | NMEA module, 5 Hz if possible | `/dev/serial0` |
| Radio | 2 x UART LoRa modules | USB-serial adapters |
| Camera | Pi camera (25 x 24 mm board), pointing down | CSI |
| Release switch | microswitch, GPIO17 to GND | closed in dispenser |
| Power | protected LiPo + 5 V regulator | 2 switches: main, radio |

The radio switch must cut the LoRa module's supply. Configure the modules on an allowed band
(for example 433 MHz at 10 mW max, or 869.4–869.65 MHz; 868.0–868.5 MHz is forbidden) and check duty-cycle law.

## 4. Analog ejection timer
Independent of the Pi (entirely analog, as in the "historical technology" mission).

- A second set of release-switch contacts shorts capacitor C (100 uF) while inside the dispenser.
- On release, C charges through R (27 kOhm + trimpot). An LM393 compares it to a 2/3 Vcc divider.
- `t = RC ln 3`, about 3.0 s. The comparator output drives a logic-level MOSFET, then the pull solenoid (with flyback diode).
- The solenoid pin holds the door tab; a light elastic pushes the astronaut out. Tether it (20 N).

Electrolytic capacitors are often +/-20 %: tune with the trimpot and measure 20 releases.

## 5. Install
On any computer:
```bash
pip install -r requirements-dev.txt
pytest -q
python -m cansat.simulate
python cad/cansat_parts.py # STL files in cad/stl/
```
On the Pi (enable I2C, serial port hardware with login shell off, and camera):
```bash
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -r requirements-pi.txt
sudo cp cansat.service /etc/systemd/system/
sudo systemctl enable --now cansat
```
The service disables Wi-Fi and Bluetooth: keep a keyboard/screen or `sudo rfkill unblock wifi` for debugging.
Adapt paths if your user is not `pi`.

Ground: `python -m tools.ground_station /dev/ttyUSB0`
Post-flight: `python -m tools.analyze logs/flight_X.csv` (needs the dev requirements).

## 6. Mechanics
PETG, 0.2 mm layers, 3 perimeters. Body diameter 76 mm, total height 196 mm. Tubes are joined by 3 M3 screws.
The sled drops into the lower tube. Hinge the door with fabric tape at its bottom edge.

Not modelled: solenoid bracket, parachute attachment hardware, switch brackets, door elastic anchors, sled anti-rotation key.
The parachute bay is only about 25 mm high: test that your 0.41 m chute fits and deploys.
Print a 20 mm test ring first to check tolerances.

## 7. Parachute
For 0.6 kg at 7 m/s with an assumed Cd of 1.5: diameter about 0.41 m. Weigh the final build and update `config.py`.

## 8. Known limitations
A reboot in mid-air re-zeroes the barometer at altitude. Landing detection relies on the barometer.
