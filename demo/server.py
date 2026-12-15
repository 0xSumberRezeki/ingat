"""Demo read-only Ingat: cari memori + riwayat fakta, data contoh saja.

Berada di LUAR paket ``ingat/`` supaya klaim "no network calls in the
core" tetap benar. Hanya Python standard library. Tidak ada tambah,
ganti, hapus, upload, atau login — semua rute GET dan hanya membaca
data contoh di ``demo/data/``.

Jalankan dari root repo:

    python demo/server.py            # http://127.0.0.1:8765
    python demo/server.py 9000       # port lain
"""

from __future__ import annotations

import html
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ingat import GudangMemori

FOLDER_DATA = Path(__file__).resolve().parent / "data"
BATAS_QUERY = 100
HOST_BAWAAN = "127.0.0.1"
PORT_BAWAAN = 8765
TIMEOUT_KONEKSI = 10  # detik; koneksi lambat/menggantung diputus


def _e(teks: object) -> str:
    """Escape semua output HTML."""
    return html.escape(str(teks), quote=True)


def _kartu(m: dict) -> str:
    status = _e(m.get("status", ""))
    tag = ", ".join(_e(t) for t in m.get("tag", []))
    return (
        "<li>"
        f"<p>{_e(m.get('teks', ''))}</p>"
        f"<small>{_e(m.get('dibuat_pada', ''))} · status: {status}"
        + (f" · tag: {tag}" if tag else "")
        + f' · <a href="/riwayat?id={quote(str(m.get("id", "")), safe="")}">'
        "lihat riwayat</a></small></li>"
    )


def _halaman(judul: str, isi: str) -> bytes:
    dokumen = (
        "<!DOCTYPE html><html lang='id'><head><meta charset='utf-8'>"
        f"<title>{_e(judul)} — Demo Ingat</title></head><body>"
        "<h1>Demo Ingat (read-only, data contoh)</h1>"
        "<form action='/cari' method='get'>"
        "<label>Cari memori: <input name='q' maxlength='100'></label> "
        "<button type='submit'>Cari</button></form>"
        f"{isi}"
        "<p><small>Demo ini hanya membaca data contoh. Tidak ada tambah, "
        "ganti, hapus, upload, atau login.</small></p>"
        "</body></html>"
    )
    return dokumen.encode("utf-8")


class PenanganDemo(BaseHTTPRequestHandler):
    """Penangan HTTP demo; gudang disuntikkan lewat atribut kelas."""

    gudang: GudangMemori
    timeout = TIMEOUT_KONEKSI

    def log_message(self, format: str, *args: object) -> None:
        pass

    def _kirim(self, kode: int, isi: bytes, kepala_saja: bool = False) -> None:
        self.send_response(kode)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(isi)))
        self.end_headers()
        if not kepala_saja:
            self.wfile.write(isi)

    def do_HEAD(self) -> None:
        self.do_GET(kepala_saja=True)

    def do_GET(self, kepala_saja: bool = False) -> None:
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        if parsed.path == "/":
            daftar = self.gudang.daftar()
            isi = (
                "<h2>Memori aktif (data contoh)</h2><ul>"
                + "".join(_kartu(m) for m in daftar)
                + "</ul>"
            )
            self._kirim(200, _halaman("Beranda", isi), kepala_saja)
        elif parsed.path == "/cari":
            q = (params.get("q", [""])[0] or "")[:BATAS_QUERY]
            hasil = self.gudang.cari(q, semua=True, batas=20)
            isi = (
                f"<h2>Hasil cari: {_e(q)}</h2><ul>"
                + "".join(_kartu(m) for m in hasil)
                + "</ul><p><a href='/'>kembali</a></p>"
            )
            self._kirim(200, _halaman("Cari", isi), kepala_saja)
        elif parsed.path == "/riwayat":
            id_memori = (params.get("id", [""])[0] or "")[:BATAS_QUERY]
            try:
                rantai = self.gudang.riwayat(id_memori)
            except KeyError:
                self._kirim(
                    404,
                    _halaman("Tidak ditemukan", "<p>Memori tidak ditemukan.</p>"),
                    kepala_saja,
                )
                return
            isi = (
                "<h2>Riwayat fakta (tertua → terbaru)</h2><ol>"
                + "".join(_kartu(m) for m in rantai)
                + "</ol><p><a href='/'>kembali</a></p>"
            )
            self._kirim(200, _halaman("Riwayat", isi), kepala_saja)
        else:
            self._kirim(
                404,
                _halaman("Tidak ditemukan", "<p>Halaman tidak ditemukan.</p>"),
                kepala_saja,
            )

    def _tolak(self) -> None:
        self._kirim(405, _halaman("Tidak diizinkan", "<p>Demo ini read-only.</p>"))

    do_POST = _tolak
    do_PUT = _tolak
    do_DELETE = _tolak
    do_PATCH = _tolak


def buat_server(
    host: str = HOST_BAWAAN,
    port: int = PORT_BAWAAN,
    folder_data: Path = FOLDER_DATA,
    timeout: float = TIMEOUT_KONEKSI,
) -> ThreadingHTTPServer:
    """Buat server demo; data contoh dibuka lewat GudangMemori (baca saja)."""
    penangan = type(
        "PenanganDemoTerikat",
        (PenanganDemo,),
        {"gudang": GudangMemori(folder_data), "timeout": timeout},
    )
    return ThreadingHTTPServer((host, port), penangan)


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    port = int(args[0]) if args else PORT_BAWAAN
    server = buat_server(port=port)
    print(
        f"Demo Ingat (read-only) di http://{HOST_BAWAAN}:{port} — Ctrl+C untuk berhenti."
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
