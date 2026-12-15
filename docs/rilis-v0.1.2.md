# Ingat v0.1.2

Rilis pemeliharaan: demo siap dipasang di server.

- Demo read-only: timeout per koneksi 10 detik, koneksi
  lambat/menggantung diputus.
- Demo read-only: dukungan HEAD (200 tanpa badan, Content-Length
  sama dengan GET; sebelumnya 501).
- Panduan deploy demo baru di `docs/deploy-demo.md`: Python 3.10+,
  user non-root, contoh unit systemd, bind 127.0.0.1 di belakang
  proxy HTTPS, tanpa domain.
- Tes bertambah jadi 33 (tes HEAD + timeout baru).

---

Maintenance release: the demo is ready to deploy on a server.

- Read-only demo: 10-second per-connection timeout; slow or hanging
  connections are dropped.
- Read-only demo: HEAD support (200 with no body, Content-Length
  matching GET; previously 501).
- New demo deployment guide in `docs/deploy-demo.md`: Python 3.10+,
  non-root user, sample systemd unit, bind 127.0.0.1 behind an HTTPS
  proxy, no domain needed.
- Test count grows to 33 (new HEAD and timeout tests).
