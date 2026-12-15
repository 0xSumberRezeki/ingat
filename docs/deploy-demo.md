# Deploy demo Ingat (read-only)

Demo di `demo/` hanya membaca data contoh tetap, tanpa akun, upload,
atau data pengguna. Write request ditolak (405). Kebutuhan sangat
kecil: satu proses Python, tanpa database dan tanpa domain sendiri.

## Kebutuhan

- Python 3.10+ (standard library saja, tanpa dependensi). Cek
  `python3 --version` ≥ 3.10 di server sebelum pasang.
- Linux apa pun (systemd untuk contoh di bawah)
- RAM/CPU minimal — satu proses kecil; 0,5 vCPU / 512 MB lebih dari cukup
- Disk: repo + data contoh, jauh di bawah 100 MB

## Menjalankan

```bash
python3 demo/server.py          # http://127.0.0.1:8765
python3 demo/server.py 9000     # port lain
```

Server mengikat `127.0.0.1` saja secara bawaan, jadi tidak terekspos
langsung ke internet. Pasang di belakang reverse proxy HTTPS milik
hosting (mis. Caddy/Nginx/Apache) yang meneruskan ke
`127.0.0.1:8765`. Domain tidak diperlukan dari sisi demo; alamat
publik ditentukan proxy/hosting.

## Contoh unit systemd (user non-root)

```ini
[Unit]
Description=Demo read-only Ingat
After=network.target

[Service]
User=ingat-demo
WorkingDirectory=/opt/ingat
Environment=PYTHONDONTWRITEBYTECODE=1
ExecStart=/usr/bin/python3 demo/server.py 8765
Restart=on-failure
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadOnlyPaths=/opt/ingat

[Install]
WantedBy=multi-user.target
```

Buat user sistem `ingat-demo` tanpa shell login, salin repo ke
`/opt/ingat` (hanya-baca untuk user itu), lalu
`systemctl enable --now ingat-demo`.

## Pemeriksaan setelah pasang

- `GET /` → 200, daftar memori contoh
- `GET /cari?q=rapat` → 200, hasil pencarian
- `GET /riwayat?id=contoh-004` → 200, rantai fakta
- `HEAD /` → 200 tanpa badan
- `POST /` → 405 (read-only)
