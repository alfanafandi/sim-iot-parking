import sqlite3
import datetime
import config
import threading

# Thread-local storage for database connections
local_storage = threading.local()

def get_db_connection():
    if not hasattr(local_storage, "connection"):
        local_storage.connection = sqlite3.connect('parking.db')
        local_storage.connection.row_factory = sqlite3.Row
    return local_storage.connection

def init_db():
    conn = sqlite3.connect('parking.db')
    cursor = conn.cursor()
    
    # Table: parking_slots
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS parking_slots (
            slot_id TEXT PRIMARY KEY,
            floor TEXT,
            zone TEXT,
            status INTEGER DEFAULT 0,
            last_updated DATETIME
        )
    ''')
    
    # Table: parking_logs
    cursor.execute('DROP TABLE IF EXISTS parking_logs')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS parking_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slot_id TEXT,
            event_type TEXT,
            status INTEGER,
            timestamp DATETIME
        )
    ''')
    
    # Sync and CLEANUP Slots from Config
    # 1. Get current valid slots from config
    valid_slots_config = set()
    for floor, zones in config.FLOOR_CONFIG.items():
        for zone, count in zones.items():
            for i in range(1, count + 1):
                valid_slots_config.add(f"{floor}-{zone}{i:02d}")

    # 2. Get existing slots in DB
    existing_slots_db = set()
    cursor.execute('SELECT slot_id FROM parking_slots')
    for row in cursor.fetchall():
        existing_slots_db.add(row[0])
        
    # 3. Add Missing Slots
    now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    for slot_id in valid_slots_config:
        if slot_id not in existing_slots_db:
            # Parse ID to get Floor/Zone (Format: L1-A01)
            parts = slot_id.split('-')
            floor = parts[0]
            zone = parts[1][0] # First char of 'A01' is 'A'
            
            print(f"[DB] Adding new slot: {slot_id}")
            cursor.execute(
                'INSERT INTO parking_slots (slot_id, floor, zone, status, last_updated) VALUES (?, ?, ?, ?, ?)',
                (slot_id, floor, zone, 0, now_str)
            )

    # 4. REMOVE Invalid Slots (Ghost Data)
    for slot_id in existing_slots_db:
        if slot_id not in valid_slots_config:
            print(f"[DB] Removing obsolete slot: {slot_id}")
            cursor.execute('DELETE FROM parking_slots WHERE slot_id = ?', (slot_id,))
    
    conn.commit()
    conn.close()

def get_all_slots():
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM parking_slots ORDER BY slot_id')
    rows = cursor.fetchall()
    results = {}
    for row in rows:
        results[row['slot_id']] = dict(row)
    return results

def get_slot_status(slot_id):
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM parking_slots WHERE slot_id = ?', (slot_id,))
    row = cursor.fetchone()
    if row:
        return dict(row)
    return None

def update_slot_status(slot_id, status, event_type):
    conn = get_db_connection()
    cursor = conn.cursor()
    # Use standard string format for SQLite compatibility
    now_str = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    cursor.execute('''
        UPDATE parking_slots 
        SET status = ?, last_updated = ? 
        WHERE slot_id = ?
    ''', (status, now_str, slot_id))
    
    cursor.execute('''
        INSERT INTO parking_logs (slot_id, event_type, status, timestamp) 
        VALUES (?, ?, ?, ?)
    ''', (slot_id, event_type, status, now_str))
    
    conn.commit()
    return now_str

def get_analytics_summary():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Total Slots
    cursor.execute('SELECT count(*) FROM parking_slots')
    total_slots = cursor.fetchone()[0]
    
    # Occupied
    cursor.execute('SELECT count(*) FROM parking_slots WHERE status = 1')
    occupied_slots = cursor.fetchone()[0]
    
    # Reserved
    cursor.execute('SELECT count(*) FROM parking_slots WHERE status = 2')
    reserved_slots = cursor.fetchone()[0]
    
    return {
        'total': total_slots,
        'occupied': occupied_slots,
        'reserved': reserved_slots,
        'empty': total_slots - occupied_slots - reserved_slots
    }

def get_hourly_analytics():
    conn = get_db_connection()
    cursor = conn.cursor()
    # Simple analytics: Count events per hour for the last 24 hours
    query = '''
        SELECT strftime('%H', timestamp) as hour, count(*) as count 
        FROM parking_logs 
        WHERE timestamp >= datetime('now', '-1 day') 
        AND event_type IN ('ENTRY', 'BOOKING')
        GROUP BY hour
        ORDER BY hour
    '''
    cursor.execute(query)
    rows = cursor.fetchall()
    return [list(row) for row in rows]

def close_connection():
    if hasattr(local_storage, "connection"):
        local_storage.connection.close()
        del local_storage.connection
