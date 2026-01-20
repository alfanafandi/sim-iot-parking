from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO
import threading
import config
import socket_service
import database
import eventlet

# Initialize Flask
app = Flask(__name__)
app.config['SECRET_KEY'] = config.SECRET_KEY

# Initialize SocketIO
socketio = SocketIO(app, async_mode='eventlet', cors_allowed_origins='*')

# Pass SocketIO instance to socket_service
socket_service.set_socketio_instance(socketio)

# Initialize Database
try:
    database.init_db()
    print("[SERVER] Database initialized successfully.")
except Exception as e:
    print(f"[SERVER] Database init failed: {e}")

# --- FLASK ROUTES ---
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/analytics')
def analytics():
    return render_template('analytics.html')

@app.route('/api/status')
def get_status():
    """API untuk mengambil status parkir dari Database"""
    try:
        data = database.get_all_slots()
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/book/<slot_id>', methods=['POST'])
def book_slot(slot_id):
    """API untuk Booking Slot"""
    try:
        slot = database.get_slot_status(slot_id)
        if not slot:
            return jsonify({"success": False, "msg": "Slot not found"}), 404
            
        if slot['status'] != config.STATUS_EMPTY:
            return jsonify({"success": False, "msg": "Slot is not available"}), 400
            
        # Update status to RESERVED
        timestamp = database.update_slot_status(slot_id, config.STATUS_RESERVED, "BOOKING")
        
        # Emit event to UI
        socketio.emit('parking_update', {
            'slot_id': slot_id,
            'status': config.STATUS_RESERVED,
            'updated_at': str(timestamp)
        })
        
        return jsonify({"success": True, "msg": "Booking successful"})
    except Exception as e:
        return jsonify({"success": False, "msg": str(e)}), 500

@app.route('/api/analytics/data')
def get_analytics_data():
    try:
        summary = database.get_analytics_summary()
        hourly = database.get_hourly_analytics()
        return jsonify({"summary": summary, "hourly": hourly})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/simulation/allocate')
def allocate_simulation_slot():
    """API untuk Client meminta ID slot kosong untuk simulasi"""
    try:
        all_slots = config.VALID_SLOTS
        active_slots = socket_service.get_connected_devices()
        
        # Find first slot that is NOT in active slots
        free_slot = None
        for slot in all_slots:
            if slot not in active_slots:
                free_slot = slot
                break
        
        if free_slot:
            return jsonify({"id": free_slot, "success": True})
        else:
            return jsonify({"success": False, "msg": "No slots available for simulation"}), 404
            
    except Exception as e:
        return jsonify({"error": str(e)}), 500

# --- STARTUP SEQUENCE ---
def start_socket_server_in_background():
    """Wrapper function to run socket server in a thread"""
    socket_service.start_server()

if __name__ == '__main__':
    # Start TCP Socket Server
    iot_thread = threading.Thread(target=start_socket_server_in_background)
    iot_thread.daemon = True
    iot_thread.start()
    
    print(f"[WEB SERVER] Starting Flask on port {config.WEB_PORT}")
    socketio.run(app, host=config.HOST, port=config.WEB_PORT, debug=False)
