"""Usage: python -m tools.ground_station /dev/ttyUSB0"""
import sys, time, serial
from cansat import telemetry, config

with serial.Serial(sys.argv[1], config.LORA_BAUD, timeout=1) as port, \
     open(f"ground_{int(time.time())}.log", "ab") as log:
    while True:
        line = port.readline()
        if not line:
            continue
        log.write(line); log.flush()
        frame = telemetry.decode(line)
        print(frame if frame else "[corrupted frame]")
