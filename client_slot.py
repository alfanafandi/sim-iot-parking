import socket
import json
import time
import random
import threading
import sys
import argparse
import urllib.request

# Configuration matches server
HOST = 'localhost'
PORT = 9995
WEB_PORT = 5005
DEVICE_ID = None 
SECRET_KEY = 'super_secret_iot_key_uas_2025' 

def get_token(device_id):
    import jwt
    import datetime
    
    payload = {
        'sub': device_id,
        'iat': datetime.datetime.utcnow(),
        'exp': datetime.datetime.utcnow() + datetime.timedelta(days=1),
        'type': 'iot_device'
    }
    encoded_jwt = jwt.encode(payload, SECRET_KEY, algorithm='HS256')
    return encoded_jwt

def request_slot_id():
    """Ask Server for a free slot ID"""
    try:
        url = f"http://{HOST}:{WEB_PORT}/api/simulation/allocate"
        with urllib.request.urlopen(url) as response:
            data = json.load(response)
            if data.get('success'):
                return data.get('id')
            else:
                print(f"[ERROR] Allocation failed: {data.get('msg')}")
                return None
    except Exception as e:
        print(f"[ERROR] Could not contact server for allocation: {e}")
        return None

def run_simulation(device_id):
    if not device_id:
        print("Requesting Slot ID from Server...")
        device_id = request_slot_id()
        if not device_id:
            print("[FATAL] Could not obtain Slot ID. Exiting.")
            return

    print(f"[{device_id}] Starting Virtual IoT Device...")
    token = get_token(device_id)
    
    status = 0
    client = None
    
    while True:
        try:
            if client is None:
                client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                client.connect((HOST, PORT))
                print(f"[{device_id}] Connected to Server {HOST}:{PORT}")
            
            # Send Data
            data = {
                'slot_id': device_id,
                'status': status,
                'auth': token
            }
            
            json_data = json.dumps(data)
            client.send(json_data.encode('utf-8'))
            print(f"[{device_id}] Sent: Status={status}")
            
            # Simulation Logic
            if status == 1:
                delay = random.randint(10, 20)
                print(f"[{device_id}] Car Parked for {delay}s...")
            else:
                delay = random.randint(5, 10)
                print(f"[{device_id}] Slot Empty for {delay}s...")
                
            time.sleep(delay)
            
            # Toggle Status
            status = 1 if status == 0 else 0
            
        except (ConnectionRefusedError, ConnectionResetError, BrokenPipeError):
            print("[ERROR] Connection Lost. Retrying in 5s...")
            client = None
            time.sleep(5)
        except KeyboardInterrupt:
            print("\n[STOP] Simulation Stopped.")
            break
        except Exception as e:
            print(f"[ERROR] {e}")
            client = None
            time.sleep(5)
    
    if client:
        client.close()
            
if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("id", nargs='?', default=None, help="Device ID (e.g. L1-A01). Leave empty to auto-assign.")
    args = parser.parse_args()
        
    run_simulation(args.id)
