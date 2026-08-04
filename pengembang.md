# 🛠️ Dokumentasi Pengembang - SysCORE

Dokumen ini ditujukan untuk pengembang yang ingin memahami arsitektur, menyiapkan lingkungan pengembangan, menjalankan pengujian, melakukan kompilasi executable, dan mengunggah kode ke GitHub.

---

## 🏗️ Arsitektur Aplikasi

SysCORE dibangun menggunakan arsitektur terpisah antara **Backend API Service** dan **Frontend GUI**:

```text
               ┌────────────────────────────────────────┐
               │         PyQt6 Desktop GUI (UI)          │
               │   (Main Window, Dashboard, Panels)     │
               └───────────────────┬────────────────────┘
                                   │ HTTP / REST API
                                   ▼
               ┌────────────────────────────────────────┐
               │        FastAPI Service (Backend)       │
               │            (Port 8765 Local)           │
               └───────┬───────────┬───────────┬────────┘
                       │           │           │
                       ▼           ▼           ▼
               ┌───────────┐ ┌───────────┐ ┌───────────┐
               │ Hardware  │ │   NBFC    │ │  Battery  │
               │ Monitor   │ │ Client    │ │ Manager   │
               │ (psutil,  │ │ (Unix     │ │ (/sys/    │
               │ py3nvml)  │ │ Socket)   │ │  class)   │
               └───────────┘ └───────────┘ └───────────┘
```

- **`main.py`**: Entry-point utama yang menjalankan server FastAPI di background thread dan meluncurkan antarmuka PyQt6.
- **`api/`**: Berisi modul endpoint REST API (`routes.py`), WebSocket (`websocket.py`), dan skema Pydantic (`schemas.py`).
- **`backend/`**: Modul pembaca hardware:
  - `hardware_monitor.py`: Pembacaan CPU, GPU (NVIDIA NVML), RAM, Storage, & Jaringan.
  - `nbfc_client.py`: Klien komunikasi Unix Domain Socket ke `nbfc_service`.
  - `power_manager.py`: Pembacaan status baterai real-time dari ACPI sysfs (`/sys/class/power_supply/`).
  - `audio_manager.py` & `keyboard_rgb.py`: Manajemen audio & LED keyboard.
- **`ui/`**: Komponen antarmuka PyQt6 (`main_window.py`, `dashboard_panel.py`, `fan_panel.py`, dll.).

---

## 🔒 Catatan Pengembang: Pengujian Hardware & Secure Boot

Dalam lingkungan pengembang maupun pengujian pengguna, perhatikan prasyarat akses hardware berikut:

1. **Monitoring Standar (`sysfs`, `psutil`, `nvml`)**:
   * Dapat diuji langsung di semua lingkungan Linux tanpa *root* atau Secure Boot khusus.
2. **Klien NBFC (`backend/nbfc_client.py`)**:
   * Memerlukan daemon `nbfc_service` berjalan dan socket `/run/nbfc_service.socket` atau `/var/run/nbfc_service.socket` tersedia.
   * **Pengujian Secure Boot**: Jika Secure Boot aktif, daemon NBFC mungkin gagal menulis ke register EC. Pastikan unit test menangani `NBFCConnectionError` secara *graceful*.
3. **Modul RGB Keyboard (`backend/keyboard_rgb.py`)**:
   * Memerlukan node `/dev/acer-gkbbl-0` dan `/sys/bus/wmi/devices/7A4DDFE7-5B5D-40B4-8595-4408E0CC7F56/`.
   * Jika modul kernel `acer-gkbbl` ditolak oleh Secure Boot (*unsigned module*), `is_available()` akan mengembalikan `False` dan UI akan menampilkan status terpisah tanpa menyebabkan aplikasi crash.

---

## 💻 Setup Lingkungan Pengembang

1. **Clone repositori dan masuk ke direktori:**
   ```bash
   git clone <URL_REPOSITORI>
   cd syscore
   ```

2. **Buat & aktifkan Virtual Environment:**
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

3. **Install dependensi pengembangan:**
   ```bash
   pip install -r requirements.txt
   pip install pytest pyinstaller
   ```

4. **Jalankan aplikasi dalam mode pengembangan:**
   ```bash
   python main.py
   ```

---

## 🧪 Pengujian Unit Test

Seluruh pengujian unit berada di folder `tests/`. Jalankan perintah berikut dari direktori utama project:

```bash
source .venv/bin/activate
PYTHONPATH=. pytest
```

Pastikan seluruh pengujian lulus (23 passed) sebelum melakukan commit kode baru.

---

## 📦 Prosedur Build Binary (PyInstaller)

Proses enkapsulasi aplikasi menjadi file executable tunggal diatur oleh file `syscore.spec` dan script `build.sh`.

Jalankan script build:
```bash
./build.sh
```

Script akan membuat folder `build/` (temporary) dan `dist/` tempat file executable biner `dist/syscore` dihasilkan.

---

## 📤 Panduan Unggah ke GitHub

### 1. Daftar File yang Boleh Di-commit / Tracked:
- `main.py` (Entry point aplikasi)
- `api/` (Endpoint, schema, dan websocket API)
- `backend/` (Logika monitoring dan klien layanan)
- `ui/` (Komponen dan panel antarmuka PyQt6)
- `tests/` (Unit test pytest)
- `build.sh` (Script kompilasi PyInstaller)
- `install.sh` (Script instalasi sistem)
- `syscore.spec` (Spesifikasi PyInstaller)
- `.gitignore` (Aturan pengabaian berkas)
- `README.md` (Dokumentasi pengguna)
- `pengembang.md` (Dokumentasi pengembang ini)

### 2. File yang TIDAK Boleh Di-commit / Ignored (Sudah di-set di `.gitignore`):
- `.venv/` (Environment lokal)
- `build/` (Berkas sementara hasil build)
- `dist/` (Hasil kompilasi biner)
- `__pycache__/` (Cache Python)
- `.pytest_cache/` (Cache Pytest)

### 3. Perintah Git untuk Unggah Pertama Kali:
```bash
git add .
git commit -m "feat: initial commit - SysCORE application"
git remote add origin https://github.com/USERNAME/syscore.git
git branch -M main
git push -u origin main
```
