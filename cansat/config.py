"""Single source of truth for hardware and physics parameters."""
G = 9.80665
RHO = 1.20                  # air density near ground [kg/m^3]
MASS = 0.60                 # kg -- WEIGH YOUR CANSAT
CHUTE_CD = 1.5              # assumed, to be identified from flight data
TARGET_SPEED = 7.0          # m/s (rules: 3 to 15)

PIN_RELEASE = 17            # microswitch: pressed inside dispenser
GPS_PORT, GPS_BAUD = "/dev/serial0", 9600
LORA_PORT, LORA_BAUD = "/dev/ttyUSB0", 9600   # UART LoRa module via USB adapter
TELEMETRY_HZ = 2            # check duty-cycle limits of your band
SAMPLE_HZ = 50
LOG_DIR = "logs"
