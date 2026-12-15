"""Tes demo read-only Ingat (demo/server.py)."""

from __future__ import annotations

import hashlib
import importlib.util
import socket
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_spec = importlib.util.spec_from_file_location(
    "demo_server", ROOT / "demo" / "server.py"
)
demo_server = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(demo_server)


class TesDemo(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = demo_server.buat_server(port=0)
        cls.port = cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()

    def _ambil(self, jalur: str) -> tuple[int, str]:
        try:
            with urllib.request.urlopen(
                f"http://127.0.0.1:{self.port}{jalur}", timeout=5
            ) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode("utf-8")

    def test_beranda_menampilkan_memori_aktif(self) -> None:
        kode, isi = self._ambil("/")
        self.assertEqual(kode, 200)
        self.assertIn("rapat tim dipindah ke Selasa", isi)
        self.assertNotIn("setiap Senin pukul 09.00", isi)

    def test_cari_menemukan_dan_escape(self) -> None:
        kode, isi = self._ambil("/cari?q=rapat")
        self.assertEqual(kode, 200)
        self.assertIn("Selasa", isi)
        kode, isi = self._ambil("/cari?q=%3Cscript%3E")
        self.assertEqual(kode, 200)
        self.assertNotIn("<script>", isi)
        self.assertIn("&lt;script&gt;", isi)

    def test_riwayat_menampilkan_rantai(self) -> None:
        kode, isi = self._ambil("/riwayat?id=contoh-004")
        self.assertEqual(kode, 200)
        self.assertIn("setiap Senin pukul 09.00", isi)
        self.assertIn("dipindah ke Selasa", isi)
        self.assertLess(isi.index("Senin"), isi.index("Selasa"))

    def test_id_tidak_dikenal_404(self) -> None:
        kode, _ = self._ambil("/riwayat?id=tidak-ada")
        self.assertEqual(kode, 404)

    def test_head_tanpa_badan(self) -> None:
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}/", method="HEAD")
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            self.assertEqual(resp.read(), b"")
            panjang = int(resp.headers["Content-Length"])
        _, isi = self._ambil("/")
        self.assertEqual(panjang, len(isi.encode("utf-8")))

    def test_timeout_per_koneksi(self) -> None:
        server = demo_server.buat_server(port=0, timeout=0.3)
        port = server.server_address[1]
        utas = threading.Thread(target=server.serve_forever, daemon=True)
        utas.start()
        try:
            mulai = time.monotonic()
            with socket.create_connection(("127.0.0.1", port), timeout=5) as s:
                s.sendall(b"GET / HTTP/1.1\r\n")  # permintaan tak selesai
                s.settimeout(5)
                data = s.recv(1024)
            self.assertLess(time.monotonic() - mulai, 4)
            self.assertTrue(data == b"" or b"408" in data or b"400" in data)
        finally:
            server.shutdown()
            server.server_close()

    def test_post_ditolak_read_only(self) -> None:
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/", data=b"x=1", method="POST"
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(ctx.exception.code, 405)

    def test_data_contoh_tidak_berubah(self) -> None:
        folder = ROOT / "demo" / "data"

        def potret() -> tuple[dict[str, str], set[str]]:
            berkas = {p.name for p in folder.iterdir() if p.is_file()}
            hash_isi = {
                nama: hashlib.sha256((folder / nama).read_bytes()).hexdigest()
                for nama in sorted(berkas)
            }
            return hash_isi, berkas

        hash_sebelum, berkas_sebelum = potret()
        self._ambil("/")
        self._ambil("/cari?q=rapat")
        self._ambil("/riwayat?id=contoh-004")
        for metode in ("POST", "PUT", "DELETE", "PATCH"):
            req = urllib.request.Request(
                f"http://127.0.0.1:{self.port}/", data=b"x=1", method=metode
            )
            with self.assertRaises(urllib.error.HTTPError) as ctx:
                urllib.request.urlopen(req, timeout=5)
            self.assertEqual(ctx.exception.code, 405)
        hash_sesudah, berkas_sesudah = potret()
        self.assertEqual(hash_sebelum, hash_sesudah)
        self.assertEqual(berkas_sebelum, berkas_sesudah)
        self.assertNotIn(".kunci", berkas_sesudah)
        self.assertNotIn("indeks.json", berkas_sesudah)
        self.assertFalse(any(n.endswith(".tmp") for n in berkas_sesudah))


if __name__ == "__main__":
    unittest.main()
