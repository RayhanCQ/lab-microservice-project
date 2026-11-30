# Sistem Peminjaman & Inventaris Laboratorium — Microservices REST + MQTT

Implementasi ini memisahkan dua tanggung jawab agar mudah dipasang pada lokasi berbeda:

```text
ESP32 Wokwi ── MQTT publik ──> Service B (lokal): peminjaman/pengembalian
                                      │ REST (HTTPS di produksi)
                                      ▼
                              Service A (cloud): inventaris alat
                                      │
                                      └── MQTT status alat ──> ESP32 Wokwi
```

## Tanggung jawab service

| Service | Lokasi | Data yang dikelola | Port |
| --- | --- | --- | --- |
| A — Inventory | cloud/VPS | alat, stok tersedia, kondisi, lokasi | `8001` |
| B — Loans | lokal kampus | mahasiswa, transaksi pinjam-kembali, jatuh tempo, denda | `8002` |

Service B **tidak mengubah database inventaris secara langsung**. Saat peminjaman, B memanggil endpoint checkout milik A. Service A melakukan pengurangan stok secara atomik; jika stok kosong atau kondisi alat bukan `baik`, A mengembalikan `409` dan transaksi pinjam tidak dibuat.

## API utama

### Service A — Inventaris

| Method | Endpoint | Kegunaan |
| --- | --- | --- |
| `GET` | `/items` | daftar alat |
| `GET` | `/items/{id}` | detail alat |
| `POST` | `/items/{id}/checkout` | kurangi stok setelah dipinjam |
| `POST` | `/items/{id}/checkin` | tambah stok saat dikembalikan |

### Service B — Peminjaman

| Method | Endpoint | Kegunaan |
| --- | --- | --- |
| `POST` | `/loans` | membuat peminjaman dan memeriksa stok ke A |
| `GET` | `/loans/{id}` | melihat transaksi dan denda berjalan |
| `POST` | `/loans/{id}/return` | pengembalian serta perhitungan denda |
| `POST` | `/iot/scan` | pintu masuk event pemindaian dari gateway MQTT |

Contoh membuat pinjaman melalui REST:

```powershell
$body = @{ student_id = 'MHS-001'; item_id = 'ALAT-001'; due_at = '2026-12-07T10:00:00+07:00' } | ConvertTo-Json
Invoke-RestMethod http://localhost:8002/loans -Method Post -ContentType 'application/json' -Body $body
```

Contoh mengembalikan alat:

```powershell
Invoke-RestMethod http://localhost:8002/loans/LOAN-ISI_ID_NYA/return -Method Post -ContentType 'application/json' -Body '{}'
```

## MQTT dan Wokwi

Topik yang digunakan:

| Topik | Pengirim → penerima | Isi |
| --- | --- | --- |
| `lab/iot/scans` | ESP32 → Service B | `checkout` atau `return` |
| `lab/iot/scans/result/{device_id}` | Service B → ESP32 | hasil pemindaian dan `loan_id` |
| `lab/inventory/items/{item_id}/status` | Service A → ESP32/dashboard | stok, kondisi, lokasi, status |
| `lab/loans/events` | Service B → dashboard | peristiwa peminjaman/pengembalian |

Folder [`wokwi`](./wokwi) berisi sketch ESP32. Tombol hijau membuat peminjaman untuk `MHS-001`, tombol kuning mengembalikan pinjaman terakhir, LED hijau menunjukkan stok tersedia, dan LED merah berarti stok habis.

1. Buat proyek ESP32 baru di [Wokwi](https://wokwi.com/), lalu salin `sketch.ino`, `diagram.json`, dan `libraries.txt` dari folder `wokwi`.
2. Jalankan kedua service dengan langkah di bawah.
3. Simulasi terhubung ke broker `test.mosquitto.org` dan dapat langsung memublikasikan event. Ganti `MQTT_HOST` untuk broker milik sendiri.

> Untuk Wokwi online, broker lokal (`localhost`) tidak dapat dijangkau langsung. Gunakan broker publik sementara seperti contoh ini, atau broker cloud/VPN yang dapat diakses internet.

## Menjalankan service

Prasyarat: Docker Desktop. Dari folder `lab-microservices`:

```powershell
docker compose up --build
```

Periksa inventaris di `http://localhost:8001/items` dan kesehatan service di `/health`.

Untuk penempatan nyata, deploy **Service A** ke VPS/cloud dan isi `INVENTORY_URL` pada **Service B** dengan URL HTTPS Service A, misalnya `https://inventory.lab-kampus.ac.id`. Service B dapat tetap berjalan pada komputer/lab lokal karena hanya membutuhkan koneksi keluar ke cloud dan MQTT.

## Aturan denda dan konsistensi

- `FINE_PER_DAY` default `5000` rupiah dan dapat diubah lewat environment variable pada Service B.
- Keterlambatan dibulatkan ke atas per 24 jam, sehingga terlambat 1 menit dikenai 1 hari denda.
- SQLite dipakai agar demonstrasi mudah dijalankan. Ganti dengan PostgreSQL sebelum produksi multi-instance.
- Stok dikurangi dalam satu transaksi SQLite di Service A, sehingga dua permintaan serentak tidak dapat meminjam unit terakhir secara bersamaan.

## Keamanan sebelum produksi

Tambahkan API key/JWT antar-service, gunakan HTTPS, broker MQTT dengan akun + TLS, dan batasi topic ACL per perangkat. Broker publik pada contoh hanya untuk demonstrasi, bukan untuk data mahasiswa sungguhan.
