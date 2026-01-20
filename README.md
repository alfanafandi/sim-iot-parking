# Smart Parking Monitoring System (IoT)

Dokumentasi ini menjelaskan secara detail mengenai proyek Sistem Monitoring Parkir Pintar berbasis IoT. Sistem ini memungkinkan pemantauan status slot parkir secara real-time, manajemen booking, dan analisis penggunaan parkir.

## Daftar Isi

1. [Tentang Proyek](#tentang-proyek)
2. [Tangkapan Layar](#tangkapan-layar)
3. [Fitur Utama](#fitur-utama)
4. [Prasyarat Sistem](#prasyarat-sistem)
5. [Instalasi](#instalasi)
6. [Cara Menjalankan](#cara-menjalankan)
7. [Dokumentasi API](#dokumentasi-api)
8. [Struktur Proyek](#struktur-proyek)
9. [Alur Kerja Teknis](#alur-kerja-teknis)

---

## Tentang Proyek

Sistem ini dirancang untuk mensimulasikan lingkungan parkir cerdas dimana sensor IoT mendeteksi keberadaan kendaraan dan mengirimkan data tersebut ke server pusat. Pengguna dapat melihat ketersediaan parkir melalui antarmuka web yang interaktif dan melakukan reservasi slot parkir.

---

## Tangkapan Layar

### Dashboard Monitoring

Halaman utama menampilkan status setiap slot parkir secara real-time.
![Dashboard Monitoring](screenshots/dashboard.png)

### Halaman Analitik

Halaman analitik menampilkan ringkasan penggunaan, hunian saat ini, dan pendapatan (simulasi).
![Halaman Analitik](screenshots/analytics.png)

---

## Fitur Utama

1.  **Real-time Monitoring**: Status parkir diperbarui seketika menggunakan teknologi WebSocket tanpa perlu refresh halaman.
2.  **Sistem Booking**: Pengguna dapat memesan slot parkir yang kosong langsung dari dashboard.
3.  **Dasbor Analitik**: Statistik penggunaan parkir, termasuk jumlah slot terisi, kosong, dan dipesan.
4.  **Simulasi IoT**: Skrip Python (`client_slot.py`) untuk mensimulasikan perilaku sensor parkir (masuk/keluar kendaraan).
5.  **Manajemen Slot Otomatis**: Konfigurasi lantai dan zona parkir yang mudah diatur melalui file konfigurasi.

---

## Prasyarat Sistem

- Python 3.8 atau lebih baru.
- Koneksi internet (untuk mengunduh paket dependensi).
- Browser modern (Chrome, Firefox, Edge).

---

## Instalasi

1.  **Siapkan Direktori Proyek**
    Pastikan semua file proyek berada dalam satu folder.

2.  **Instal Dependensi**
    Jalankan perintah berikut di terminal untuk menginstal pustaka Python yang dibutuhkan:
    ```bash
    pip install -r requirements.txt
    ```
    Isi `requirements.txt`:
    - `flask`
    - `flask-socketio`
    - `eventlet`
    - `pyjwt`

---

## Cara Menjalankan

### 1. Menjalankan Server

Jalankan server utama yang akan menghosting web dashboard dan menerima koneksi dari sensor.

```bash
python server.py
```

_Output sukses akan menampilkan informasi bahwa server berjalan di port 5005 dan socket server di port 9995._

### 2. Membuka Dashboard

Buka browser dan navigasikan ke:
`http://localhost:5005`

### 3. Menjalankan Simulasi Sensor (Opsional)

Untuk menguji sistem tanpa sensor fisik, gunakan skrip simulasi Client. Buka terminal baru dan jalankan:

```bash
python client_slot.py
```

Anda juga bisa menentukan ID slot tertentu:

```bash
python client_slot.py L1-A05
```

_Skrip ini akan secara acak mengubah status slot antara kosong dan terisi untuk mensimulasikan kendaraan keluar-masuk._

---

## Dokumentasi API

Sistem menyediakan beberapa Endpoint API HTTP untuk interaksi:

### 1. Cek Status Parkir

- **URL**: `/api/status`
- **Method**: `GET`
- **Deskripsi**: Mengambil data terbaru seluruh slot parkir.
- **Response**: JSON Object berisi daftar slot dan statusnya.

### 2. Booking Slot

- **URL**: `/api/book/<slot_id>`
- **Method**: `POST`
- **Deskripsi**: Melakukan reservasi pada slot tertentu.
- **Contoh**: `/api/book/L1-A01`
- **Response**:
  ```json
  {
    "success": true,
    "msg": "Booking successful"
  }
  ```

### 3. Data Analitik

- **URL**: `/api/analytics/data`
- **Method**: `GET`
- **Deskripsi**: Mengambil ringkasan statistik dan data per jam.

---

## Struktur Proyek

Berikut adalah penjelasan fungsi dari file-file utama dalam proyek:

- **`server.py`**: Kode server utama menggunakan Flask. Menangani rute HTTP, inisialisasi database, dan menjalankan thread Socket server.
- **`database.py`**: Modul manajemen database (SQLite). Menangani pembuatan tabel, query status, update data, dan pencatatan log historis.
- **`socket_service.py`**: Layanan khusus untuk menangani koneksi TCP dari perangkat IoT (sensor). Melakukan autentikasi token dan broadcast update ke klien web via WebSocket.
- **`client_slot.py`**: Program klien simulasi yang bertindak sebagai sensor parkir.
- **`config.py`**: File konfigurasi sentral yang menyimpan pengaturan port, secret key, dan layout slot parkir.
- **`utils.py`**: Fungsi bantuan, terutama untuk verifikasi token JWT perangkat.
- **`parking.db`**: File database SQLite (dibuat otomatis saat dijalankan).
- **`templates/`**: Folder berisi file HTML untuk antarmuka web (`index.html`, `analytics.html`).

---

## Alur Kerja Teknis

1.  **Inisialisasi**: Saat `server.py` dijalankan, database diinisialisasi dan server membuka dua port: HTTP (5005) untuk Web dan TCP (9995) untuk Sensor.
2.  **Koneksi Sensor**: Sensor (`client_slot.py`) terhubung ke TCP Port 9995 dan mengirimkan data status (0/1) beserta token autentikasi.
3.  **Proses Data**:
    - `socket_service.py` memvalidasi token.
    - Jika valid, status disimpan ke `parking.db` melalui `database.py`.
    - Sistem memancarkan event `parking_update` melalui WebSocket.
4.  **Update UI**: Halaman web menerima event WebSocket dan langsung mengubah warna indikator slot parkir (Hijau=Kosong, Merah=Terisi, Kuning=Reserved).
