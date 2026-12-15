# AGENTS.md — Konteks Proyek Ingat

File konteks pendek untuk agen AI yang bekerja di repo ini (padanan CLAUDE.md).
Baca berkas ini sebelum mengubah apa pun.

## Ringkas

- **Ingat** v0.1.2 — memori lokal-first untuk agen AI: privat secara bawaan, paham garis waktu, berbahasa Indonesia.
- Python **stdlib murni** (tanpa dependensi), Python ≥3.10, lisensi Apache-2.0.

## Berkas kunci

- `ingat/inti.py` — `GudangMemori`: penyimpanan & pengambilan memori lokal.
- `ingat/ekstrak.py` — ekstraksi fakta dari teks.
- `ingat/cli.py` — perintah: `tambah`, `cari`, `daftar`, `ganti`, `riwayat`, `ekstrak`, `statistik`.
- `tests/test_ingat.py` + `tests/test_perbaikan_audit.py` + `tests/test_demo.py` — 33 tes unittest (stdlib); yang kedua regresi perbaikan audit Ember 10 Des 2026 (simpan atomik, muat toleran, kunci dua penulis, salinan defensif), yang ketiga tes demo read-only.

## Keputusan desain (jangan diubah tanpa persetujuan pemilik)

- **Lokal-first & privat secara bawaan**: data memori tidak pernah dikirim ke layanan luar oleh tool ini.
- Tanpa dependensi pihak ketiga: stdlib saja.

## Perintah penting

```bash
python3 -m unittest discover -s tests -v   # 33 tes harus hijau
ruff check ingat tests && ruff format --check ingat tests
```

## Standar

- Ikuti skill `standar-kode`: PEP 8 + ruff, tes hijau sebelum–sesudah, tanpa perubahan perilaku saat merapikan.
- CI GitHub Actions menjalankan ruff + unittest pada setiap push/PR.
