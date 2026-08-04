# SysCORE - System & Hardware Control Panel for Linux

**SysCORE** adalah aplikasi desktop berbasis Linux untuk memantau performa sistem secara *real-time* dan mengontrol beberapa modul perangkat keras seperti kipas, keyboard RGB, dan audio, melalui antarmuka PyQt6.

---

## 🤔 Latar Belakang

Proyek ini muncul dari kebutuhan pribadi pengembang. Laptop yang digunakan menjalankan Linux, dan **tidak ada padanan NitroSense** (utilitas kontrol kipas & performa bawaan Acer untuk Windows) yang tersedia di Linux secara resmi.

Karena tidak ada cara mudah untuk mengontrol kecepatan kipas dari sisi Linux, pengembang membangun antarmuka sendiri yang memanfaatkan **NBFC (NoteBook Fan Control)** — sebuah layanan pihak ketiga untuk Linux — sebagai tulang punggung kontrol kipas.

Fitur-fitur lain seperti monitoring CPU, RAM, audio, dan baterai sebenarnya **sudah tersedia lewat tools bawaan Linux**. Fitur-fitur tersebut ditambahkan ke dalam SysCORE lebih sebagai pelengkap agar semua informasi bisa diakses dari satu tempat.

> **Catatan:** Proyek ini bersifat eksperimen. Tidak semua bagian kode ditulis sendiri oleh pengembang — beberapa modul memanfaatkan library dan layanan pihak ketiga. Pengembang sendiri masih bergantung pada komponen eksternal (NBFC, driver kernel kustom, dll.), sehingga **jika terjadi masalah atau kerusakan sistem, hal tersebut di luar tanggung jawab pengembang.**

---

## ✨ Fitur

| Fitur | Keterangan | Sumber Data |
| :--- | :--- | :--- |
| 📊 **Monitoring Real-time** | CPU, GPU (NVIDIA), RAM, Disk, Jaringan, Baterai | `psutil`, `py3nvml`, `sysfs` Linux |
| 🔋 **Info Baterai** | Level, status charge, kondisi sel | `/sys/class/power_supply/` (ACPI sysfs) |
| ❄️ **Kontrol Kipas** | Atur kecepatan kipas secara manual | NBFC Service (pihak ketiga) |
| ⌨️ **Keyboard RGB** | Atur kecerahan & warna LED keyboard | Driver kernel `acer-gkbbl` (pihak ketiga) |
| 🔊 **Audio** | Volume, mikrofon, preset, pemilihan perangkat | PipeWire / PulseAudio (bawaan Linux) |

---

## ⚙️ Teknologi yang Digunakan

### Kode Internal (Buatan Sendiri)
- **PyQt6 UI** — antarmuka desktop dengan tema gelap
- **FastAPI local server** — server lokal (port 8765) penghubung UI dan backend
- **`backend/nbfc_client.py`** — komunikasi langsung ke daemon NBFC via Unix Socket
- **`backend/power_manager.py`** — pembacaan data baterai dari ACPI sysfs
- **`backend/keyboard_rgb.py`** — penulisan payload ke node `/dev/acer-gkbbl-0`
- **`backend/audio_manager.py`** — integrasi audio via PulseAudio/PipeWire
- **`backend/hardware_monitor.py`** — agregasi data CPU, RAM, Disk, Jaringan, GPU

### Library Pihak Ketiga
- `PyQt6` — framework UI
- `FastAPI` + `Uvicorn` — server REST API lokal
- `psutil` — statistik sistem OS
- `py3nvml` — pembacaan data GPU NVIDIA
- `Pydantic` — validasi data API
- `PyInstaller` — bundling ke file executable

### Layanan / Driver Eksternal
- **NBFC Service** (`nbfc_service`) — daemon kontrol kipas, bukan bagian dari SysCORE
- **Driver `acer-gkbbl` / `facer`** — modul kernel kustom untuk RGB keyboard, bukan bagian dari SysCORE
- **ACPI sysfs & PipeWire/PulseAudio** — antarmuka bawaan Linux

---

## 📋 Persyaratan Sistem

- **OS**: Linux (Ubuntu 22.04 / 24.04 atau distro Debian-based)
- **Arsitektur**: x86_64

---

## ⚠️ Keterbatasan & Dependensi Pihak Ketiga

Dua fitur utama SysCORE bergantung pada komponen eksternal yang **harus dipasang dan dikonfigurasi secara terpisah**.

### Kontrol Kipas (NBFC)

Fitur ini **tidak akan berfungsi** tanpa `nbfc_service` berjalan di sistem.

```bash
# Aktifkan layanan NBFC
sudo systemctl enable --now nbfc

# Konfigurasi profil laptop (lakukan sekali)
nbfc config -a
```

**Perhatian Secure Boot:** NBFC menulis langsung ke register *Embedded Controller* (EC) laptop. Jika Secure Boot aktif, kernel Linux akan memblokir akses ini. Jika kipas tidak merespons, coba nonaktifkan Secure Boot di BIOS/UEFI.

**Konflik dengan `thermald`:** Pada beberapa laptop Intel, daemon `thermald` bisa menimpa pengaturan kipas. Jika kipas selalu kembali ke mode otomatis:
```bash
sudo systemctl stop thermald
sudo systemctl disable thermald
```

### Keyboard RGB (Driver Kernel)

Fitur ini **tidak akan berfungsi** tanpa driver `acer-gkbbl` atau `facer` terpasang. Driver ini menyediakan node `/dev/acer-gkbbl-0` yang dibaca oleh SysCORE.

**Perhatian Secure Boot:** Modul kernel yang tidak memiliki tanda tangan digital akan ditolak oleh kernel saat Secure Boot aktif. Solusi: nonaktifkan Secure Boot, atau daftarkan sertifikat driver ke MOK via `mokutil`.

Jika driver tidak tersedia, SysCORE tetap berjalan normal — panel RGB hanya akan menampilkan status "tidak tersedia".

---

## 💾 Instalasi & Penggunaan

### Opsi 1: Instalasi ke Sistem (Direkomendasikan)

```bash
./install.sh
```

Setelah selesai, SysCORE bisa dibuka dari menu aplikasi Ubuntu atau lewat terminal:

```bash
syscore
```

### Opsi 2: Jalankan Langsung (Portabel)

```bash
./dist/syscore
```

---

## ⚡ Disclaimer

Proyek ini dibuat untuk kebutuhan pribadi dan masih bersifat eksperimen. Pengembang tidak menjamin kompatibilitas dengan semua konfigurasi hardware. Segala risiko yang muncul dari penggunaan aplikasi ini — termasuk akibat dari komponen pihak ketiga yang digunakan — **sepenuhnya menjadi tanggung jawab pengguna.**

---

## 📜 Lisensi

Project ini dilisensikan di bawah **MIT License**.


