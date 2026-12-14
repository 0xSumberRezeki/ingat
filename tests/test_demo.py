"""Tes demo read-only Ingat (demo/server.py)."""

from __future__ import annotations

import importlib.util
import threading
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

    def test_post_ditolak_read_only(self) -> None:
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}/", data=b"x=1", method="POST"
        )
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            urllib.request.urlopen(req, timeout=5)
        self.assertEqual(ctx.exception.code, 405)


if __name__ == "__main__":
    unittest.main()
