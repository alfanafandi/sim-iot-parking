import socket
import threading
import json
import config
import utils
import database
from datetime import datetime

# Global reference to Flask SocketIO object
socketio_app = None

# Track Connected Devices (Slot IDs)
# Used for Simulation ID Allocation
connected_devices = set()

def set_socketio_instance(sio):
    global socketio_app
    socketio_app = sio

def get_connected_devices():
    return list(connected_devices)

def handle_client_connection(client_socket, address):
    print(f"[NEW CONNECTION] {address} connected.")
    current_slot_id = None
    
    try:
        while True:
            data_bytes = client_socket.recv(1024)
            if not data_bytes:
                break
            
            data_str = data_bytes.decode('utf-8')
            try:
                message = json.loads(data_str)
                
                # 1. AUTHENTICATION
                token = message.get('auth')
                payload = utils.verify_device_token(token)
                
                if not payload:
                    print(f"[{address}] Auth Failed.")
                    error_msg = json.dumps({"status": "error", "msg": "Unauthorized"})
                    client_socket.send(error_msg.encode('utf-8'))
                    continue

                # 2. PROCESS DATA
                slot_id = message.get('slot_id')
                sensor_status = message.get('status')
                
                # Register connection
                if current_slot_id is None:
                    current_slot_id = slot_id
                    connected_devices.add(slot_id)
                
                # Check DB for current status
                current_slot = database.get_slot_status(slot_id)
                if current_slot:
                    current_status = current_slot['status']
                    
                    new_status = sensor_status
                    # Reserved Priority Logic
                    if current_status == config.STATUS_RESERVED and sensor_status == config.STATUS_EMPTY:
                        new_status = config.STATUS_RESERVED
                    
                    try:
                        timestamp = database.update_slot_status(
                            slot_id, 
                            new_status, 
                            event_type="ENTRY" if new_status == 1 else "EXIT"
                        )
                        print(f"[{slot_id}] DB Update Success: {current_status} -> {new_status}")
                    except Exception as db_err:
                        print(f"[{slot_id}] DB ERROR: {db_err}")
                        import traceback
                        traceback.print_exc()
                        continue # Skip to next loop if DB fails

                    # 3. TRIGGER WEBSOCKET
                    if socketio_app:
                        try:
                            socketio_app.emit('parking_update', {
                                'slot_id': slot_id,
                                'status': new_status,
                                'updated_at': str(timestamp)
                            })
                            print(f"[{slot_id}] WS Emit Success")
                        except Exception as ws_err:
                             print(f"[{slot_id}] WS ERROR: {ws_err}")

            except json.JSONDecodeError:
                print(f"[{address}] Invalid JSON")
                
    except Exception as e:
        print(f"[ERROR] {address}: {e}")
    finally:
        client_socket.close()
        if current_slot_id:
            connected_devices.discard(current_slot_id)
        database.close_connection() 
        print(f"[DISCONNECT] {address} disconnected.")

def start_server():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((config.HOST, config.SOCKET_PORT))
    server.listen(50) 
    
    print(f"[SOCKET SERVER] Listening on {config.HOST}:{config.SOCKET_PORT}")
    
    while True:
        client_sock, addr = server.accept()
        thread = threading.Thread(target=handle_client_connection, args=(client_sock, addr))
        thread.daemon = True 
        thread.start()
