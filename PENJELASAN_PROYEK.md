# Penjelasan Proyek Smart Parking System (IoT)

Dokumen ini menjelaskan alur kerja dan fungsi kode dari sistem parkir pintar yang ada di proyek ini. Penjelasan dibuat sederhana agar mudah dipahami.

## 1. Apa ini?

Ini adalah sistem **Smart Parking** berbasis IoT (Internet of Things). Sistem ini memantau status slot parkir (Kosong/Terisi) secara _real-time_ dan menampilkannya di halaman web. Pengguna juga bisa melakukan _booking_ slot parkir lewat web.

## 2. Bagaimana Alurnya? (Workflow)

Bayangkan sebuah mall dengan tempat parkir canggih.

### A. Alur Deteksi Parkir (Otomatis)

1.  **Sensor Bekerja (`client_slot.py`)**: Di setiap slot parkir, ada "sensor" (disimulasikan oleh program ini). Sensor ini mendeteksi apakah ada mobil parkir atau slotnya kosong.
2.  **Kirim Data**: Sensor mengirim data status (0 = Kosong, 1 = Ada Mobil) ke **Server** melalui jaringan internet (Socket TCP).
3.  **Server Menerima (`socket_service.py`)**: Server menerima laporan dari sensor, memverifikasi keamanan (token), lalu menyimpan status terbaru ke **Database**.
4.  **Tampil di Layar (`server.py` + Web)**: Server memberitahu halaman web secara langsung (_real-time_) bahwa status parkir berubah. Jadi, warna kotak parkir di layar monitor akan berubah seketika tanpa perlu _refresh_ halaman.

### B. Alur Booking (Pemesanan)

1.  **User Membuka Web**: Pengguna melihat denah parkir di web.
2.  **Klik Booking**: Pengguna mengklik slot kosong untuk memesan.
3.  **Server Mengunci**: Server mengubah status slot tersebut menjadi **Reserved (2)** di database.
4.  **Update**: Slot tersebut ditandai "Dipesan" dan tidak bisa dimasuki orang lain sampai pemesan datang.

---

## 3. Penjelasan Struktur File

Berikut adalah fungsi dari setiap file penting di proyek ini:

- **`config.py`**: "Buku Aturan". Mengatur konfigurasi seperti port, kunci rahasia, dan layout parkir (Lantai & Zona).
- **`database.py`**: "Memori". Menyimpan status slot ke dalam file `parking.db` agar data tidak hilang meskipun aplikasi direstart.
- **`server.py`**: "Otak Utama". Mengelola website, menerima API request, dan mengatur komunikasi WebSocket ke browser.
- **`socket_service.py`**: "Pintu Masuk Sensor". Khusus menangani data yang dikirim oleh sensor IoT.
- **`client_slot.py`**: "Sensor Palsu". Program simulasi yang pura-pura menjadi sensor parkir untuk testing.

---

## 4. Bedah Kode (Contoh & Penjelasan)

Berikut adalah contoh potongan kode inti dan penjelasannya.

### A. Sensor Mengirim Data (`client_slot.py`)

Ini adalah bagian kode di mana sensor mengirim laporan ke server.

```python
# client_slot.py

# 1. Siapkan data yang mau dikirim
data = {
    'slot_id': device_id,  # Contoh: "L1-A01"
    'status': status,      # 0 (Kosong) atau 1 (Ada Mobil)
    'auth': token          # Tiket masuk (Password/Token)
}

# 2. Kemas data jadi format JSON (teks)
json_data = json.dumps(data)

# 3. Kirim ke server lewat kabel (Socket)
client.send(json_data.encode('utf-8'))
```

> **Penjelasan:** Bayangkan sensor menulis surat: "Saya slot L1-A01, status saya sekarang TERISI, ini tiket izin saya." Lalu surat itu dimasukkan amplop (JSON) dan dikirim ke pos satpam (Server).

### B. Server Menerima & Mengolah Data (`socket_service.py`)

Ini yang terjadi di server saat menerima data dari sensor.

```python
# socket_service.py

# 1. Terima surat dari sensor
data_str = data_bytes.decode('utf-8')
message = json.loads(data_str)

# 2. Cek Tiket (Keamanan)
if not utils.verify_device_token(message.get('auth')):
    return "Ditolak! Kamu siapa?"

# 3. Simpan ke Database (Catat di buku induk)
# "Update slot ini jadi status baru..."
database.update_slot_status(slot_id, new_status, "ENTRY")

# 4. Teriak ke Orang-orang di Web (Real-time update)
# "Woy, Slot L1-A01 sekarang penuh!"
socketio_app.emit('parking_update', {
    'slot_id': slot_id,
    'status': new_status
})
```

> **Penjelasan:** Server membaca surat, memastikan pengirimnya valid, mencatat perubahannya di buku besar (Database), lalu menggunakan pengeras suara (SocketIO) untuk memberitahu semua orang yang sedang melihat website.

### C. Booking Lewat API (`server.py`)

Ini kode yang dijalankan saat kamu klik tombol "Booking" di website.

```python
# server.py

@app.route('/api/book/<slot_id>', methods=['POST'])
def book_slot(slot_id):
    # 1. Cek dulu, slotnya kosong gak?
    slot = database.get_slot_status(slot_id)
    if slot['status'] != 0: # Kalau tidak 0 (Kosong)
        return "Gagal, slot sudah penuh!"

    # 2. Kalau aman, ubah status jadi 2 (RESERVED/BOOKING)
    database.update_slot_status(slot_id, 2, "BOOKING")

    # 3. Kabari semua orang lewat web agar kotaknya jadi Kuning (Reserved)
    socketio.emit('parking_update', {
        'slot_id': slot_id,
        'status': 2
    })

    return "Berhasil Booking!"
```

> **Penjelasan:** Saat user minta booking, server mengecek ketersediaan. Jika kosong, server langsung "menandai" slot itu sebagai milik pemesan (Reserved) dan memberitahu database serta tampilan web agar tidak diambil orang lain.
