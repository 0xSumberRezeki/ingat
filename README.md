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
git clone https://github.com/0xSumberRezeki/ingat.git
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

## Tes

```bash
python3 -m unittest discover -s tests -v
```

## Peta jalan v0.2

- Embedding lokal opsional untuk pencarian semantik (tetap tanpa cloud).
- Ekstraksi pola Indonesia yang lebih kaya: tanggal relatif lengkap
  ("besok", "minggu depan", "bulan lalu"), negasi ganda, kalimat majemuk.
- Ekspor/impor gudang (JSON/CSV) dan perintah `ingat ekspor`.
- API Python yang lebih lengkap untuk ditanam di agen (mode konteks:
  suntik ringkasan memori aktif ke prompt).
- Kunci berkas (file lock) untuk penulisan bersamaan yang aman.

## Lisensi

Apache License 2.0 — lihat [LICENSE](LICENSE).

---

## English summary

**Ingat** ("to remember") is a local-first memory layer for AI agents,
written from scratch in dependency-free Python (stdlib only, ≥ 3.10).
Memories live as plain JSONL files on the user's own machine — no
cloud, no telemetry, no auto-issued credentials. It implements simple
temporal reasoning: replacing a fact never overwrites it; the old fact
is marked *superseded* and linked both ways, so searches return only
the current state while full decision history stays traceable. A
pattern-based extractor recognises Indonesian decision, preference,
rule, and fact sentences (v0.1 is regex-based, not an LLM — stated
plainly). Inspired by Mem0's temporal-memory concept; this is an
independent implementation. Apache-2.0 licensed.
