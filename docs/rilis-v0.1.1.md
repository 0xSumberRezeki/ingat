# Ingat v0.1.1

Rilis pemeliharaan pertama.

- Perbaikan audit internal 10 Desember 2026: simpan atomik, muat
  toleran terhadap baris rusak, kunci dua penulis, salinan defensif —
  dijaga 15 tes regresi.
- Gitleaks di CI: pemindaian rahasia pada setiap push dan pull request.
- Demo read-only baru di `demo/`: cari memori dan telusuri riwayat
  fakta dari data contoh, hanya Python standard library, di luar paket
  inti. Jalankan `python demo/server.py`.
- Tautan repositori diperbaiki ke organisasi sumberrezeki-labs.

---

First maintenance release.

- Internal audit fixes from 10 December 2026: atomic saves, tolerant
  loading of damaged lines, two-writer locking, defensive copies —
  covered by 15 regression tests.
- Gitleaks in CI: secret scanning on every push and pull request.
- New read-only demo in `demo/`: search memories and follow a fact's
  history on sample data, Python standard library only, outside the
  core package. Run `python demo/server.py`.
- Repository links updated to the sumberrezeki-labs organization.
