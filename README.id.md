[English](README.md) | Bahasa Indonesia

# Ingat

**Memori lokal-first untuk agen AI: privat secara bawaan, paham garis waktu, berbahasa Indonesia.**

Agen AI mudah "lupa": percakapan panjang membuat konteks menipis, dan
keputusan yang sudah diganti di tengah jalan sering tetap dipakai agen
karena versi lamanya tidak pernah ditandai sebagai usang. Lapisan memori
berbasis cloud menyelesaikan itu dengan harga yang tidak selalu perlu
dibayar: data memori pengguna dikirim ke server pihak ketiga, dan agen
diberi kuasa membuat kredensialnya sendiri.

**Ingat** mengambil jalan sebaliknya: memori disimpan sebagai file teks
biasa di mesin pengguna sendiri, fakta lama tidak pernah ditimpa —
hanya ditandai *digantikan* dan tetap bisa ditelusuri — dan ekstraksi
kalimatnya memahami pola Bahasa Indonesia sejak hari pertama.

> Terinspirasi oleh konsep memori temporal Mem0 (mem0ai/mem0, Apache-2.0);
> Ingat adalah implementasi independen yang ditulis dari nol.

## Empat perbaikan dibanding pendekatan cloud

1. **Lokal-first total.** Penyimpanan file lokal (JSONL + indeks JSON)
   di folder pilihan pengguna (default `~/.ingat/`). Tanpa cloud, tanpa
   telemetri, tanpa satu pun panggilan jaringan di kode inti. Python
   murni pustaka standar — nol dependensi.
2. **Penalaran temporal.** Setiap memori punya status `aktif` atau
   `digantikan` dan tautan dua arah `menggantikan` ↔ `digantikan_oleh`.
   Operasi `ganti` tidak menghapus sejarah; pencarian secara bawaan
   hanya mengembalikan keadaan terbaru, dan `riwayat` menelusuri
   rantai perubahan sebuah fakta dari versi pertama sampai terakhir.
3. **Ekstraksi Bahasa Indonesia.** Modul ekstraksi berbasis pola
   mengenali kalimat keputusan ("saya putuskan…", "keputusannya…"),
   preferensi ("saya suka…", "aku mau…"), aturan ("jangan…", "selalu…",
   "tidak lagi…"), dan fakta — termasuk penanda tanggal relatif
   sederhana seperti "hari ini". *(Jujur: v0.1 berbasis pola kata,
   bukan LLM.)*
4. **Tanpa kredensial otomatis.** Tidak ada fitur membuat akun atau
   API key. Tidak ada apa pun yang meninggalkan mesin.

## Pasang

Butuh Python ≥ 3.10.

```bash
git clone https://github.com/sumberrezeki-labs/ingat.git
cd ingat
pip install .
```

Perintah `ingat` kini tersedia. Folder data bisa dipilih lewat
`--dir <folder>` atau variabel lingkungan `INGAT_DIR`.

## Contoh pakai

```console
$ ingat tambah "Saya suka kopi tubruk tanpa gula" --tag preferensi
Tersimpan:
[8718f7a5] (aktif, ...) [tag: preferensi]
  Saya suka kopi tubruk tanpa gula

$ ingat tambah "Keputusannya: posting contoh setiap hari pukul 19.00" --tag keputusan
Tersimpan:
[9b743330] (aktif, ...) [tag: keputusan]
  Keputusannya: posting contoh setiap hari pukul 19.00

$ ingat ganti 9b743330 "Keputusannya: posting contoh setiap hari pukul 20.00"
Memori 9b743330 digantikan (riwayatnya tetap tersimpan). Baru:
[7c8a5be6] (aktif, ...) [tag: keputusan]
  Keputusannya: posting contoh setiap hari pukul 20.00

$ ingat cari posting
[7c8a5be6] (aktif, ...) [tag: keputusan]
  Keputusannya: posting contoh setiap hari pukul 20.00
```

Perhatikan: `cari` hanya menampilkan keputusan **terbaru**. Yang lama
tidak hilang — ia bisa ditelusuri:

```console
$ ingat riwayat 7c8a5be6
[9b743330] (digantikan, ...) [tag: keputusan]
  Keputusannya: posting contoh setiap hari pukul 19.00
-> [7c8a5be6] (aktif, ...) [tag: keputusan]
->   Keputusannya: posting contoh setiap hari pukul 20.00
```

Ekstraksi dari teks bebas:

```console
$ ingat ekstrak "Hari ini saya putuskan berangkat pukul enam. Saya suka suasana pagi. Jangan lupa membawa payung."
- (keputusan) Hari ini saya putuskan berangkat pukul enam.
- (preferensi) Saya suka suasana pagi.
- (aturan) Jangan lupa membawa payung.

$ ingat ekstrak --simpan "Aku mau fokus ke tema hewan bulan ini."
- (preferensi) Aku mau fokus ke tema hewan bulan ini.
  tersimpan sebagai [edd7cd5b]
```

Perintah lain: `ingat daftar [--semua]`, `ingat cari <kata> [--semua]`,
`ingat statistik`.

## Format data

Satu memori = satu baris JSON di `memori.jsonl`:

```json
{"id": "7c8a5be6", "teks": "Keputusannya: posting contoh setiap hari pukul 20.00", "dibuat_pada": "2026-12-01T08:59:36+07:00", "status": "aktif", "menggantikan": "9b743330", "digantikan_oleh": null, "tag": ["keputusan"]}
```

`indeks.json` menyimpan daftar id aktif dan hitungan status; ia
dibangun ulang otomatis pada setiap penyimpanan. Karena formatnya
teks biasa, gudang memori bisa dibaca, dicadangkan, dan diaudit dengan
alat apa pun — termasuk mata manusia.

Pencarian memakai skor kata kunci sederhana (frekuensi kata cocok +
bonus tag), deterministik, tanpa embedding.

## Batas jujur

- Ekstraksi v0.1 berbasis pola kata (regex), bukan LLM — kalimat di
  luar pola yang dikenal bisa luput atau salah jenis.
- Pencarian hanya skor kata kunci, tanpa pemahaman semantik/embedding.
- Penanda tanggal relatif baru sebatas "hari ini"; "besok", "minggu
  depan", dan sejenisnya belum ditangani.
- Kunci berkas (file lock) baru berlaku di Linux dan macOS: penulisan
  dari dua proses ke gudang yang sama diantrikan dengan kunci eksklusif
  (fcntl). Di Windows belum ada kunci, jadi hindari menulis ke satu
  gudang dari dua proses sekaligus.

## Demo

Demo web read-only tersedia di `demo/`, di luar paket `ingat/` supaya
inti tetap tidak melakukan panggilan jaringan. Hanya memakai Python
standard library dan data contoh tetap — cari memori dan telusuri
riwayat perubahan satu fakta; tanpa tambah, ganti, hapus, upload,
atau login.

```bash
python demo/server.py        # http://127.0.0.1:8765
```

![Demo: memori aktif](docs/demo/daftar-memori.png)

![Demo: riwayat fakta, Senin digantikan Selasa](docs/demo/riwayat-fakta.png)

Tangkapan dirender dari keluaran HTML asli server demo.
Panduan deploy: [docs/deploy-demo.md](docs/deploy-demo.md).

## Tes

```bash
python3 -m unittest discover -s tests -v
```

33 tes, semua lulus (termasuk 15 tes regresi dari tinjauan keamanan
internal 10 Desember dan 8 tes untuk demo read-only).

## Peta jalan v0.2

- Embedding lokal opsional untuk pencarian semantik (tetap tanpa cloud).
- Ekstraksi pola Indonesia yang lebih kaya: tanggal relatif lengkap
  ("besok", "minggu depan", "bulan lalu"), negasi ganda, kalimat majemuk.
- Ekspor/impor gudang (JSON/CSV) dan perintah `ingat ekspor`.
- API Python yang lebih lengkap untuk ditanam di agen (mode konteks:
  suntik ringkasan memori aktif ke prompt).
- Kunci berkas untuk Windows (saat ini hanya Linux/macOS).

## Lisensi

Apache License 2.0 — lihat [LICENSE](LICENSE).
