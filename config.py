import threading

# Network Configuration
HOST = '0.0.0.0'
SOCKET_PORT = 9995
WEB_PORT = 5005

# Security
SECRET_KEY = 'super_secret_iot_key_uas_2025' 
ALGORITHM = 'HS256'


FLOOR_CONFIG = {
    'L1': {
        'A': 20 
    },
    'L2': {
        'B': 20
    }
}


VALID_SLOTS = []
for floor, zones in FLOOR_CONFIG.items():
    for zone, count in zones.items():
        for i in range(1, count + 1):
            VALID_SLOTS.append(f"{floor}-{zone}{i:02d}")

STATUS_EMPTY = 0
STATUS_OCCUPIED = 1
STATUS_RESERVED = 2
