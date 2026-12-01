"""Tes untuk Ingat — murni unittest (pustaka standar), tanpa pytest.

Jalankan:  python3 -m unittest discover -s tests -v
"""

import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ingat import GudangMemori
from ingat.ekstrak import ekstrak


class TesGudang(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.g = GudangMemori(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_tambah_dan_ambil(self):
        m = self.g.tambah("Saya suka kopi tubruk", tag=["preferensi"])
        self.assertEqual(m["status"], "aktif")
        self.assertEqual(self.g.ambil(m["id"])["teks"], "Saya suka kopi tubruk")

    def test_persisten_antar_instans(self):
        self.g.tambah("Fakta yang harus bertahan")
        g2 = GudangMemori(self._tmp.name)
        self.assertEqual(len(g2.daftar()), 1)

    def test_ganti_tidak_menghapus_sejarah(self):
        lama = self.g.tambah("Keputusannya: rapat setiap Senin")
        baru = self.g.ganti(lama["id"], "Keputusannya: rapat setiap Rabu")
        self.assertEqual(self.g.ambil(lama["id"])["status"], "digantikan")
        self.assertEqual(baru["menggantikan"], lama["id"])
        self.assertEqual(self.g.ambil(lama["id"])["digantikan_oleh"], baru["id"])

    def test_cari_default_hanya_aktif(self):
        lama = self.g.tambah("Posting pukul tujuh malam")
        self.g.ganti(lama["id"], "Posting pukul delapan malam")
        hasil = self.g.cari("posting")
        self.assertEqual(len(hasil), 1)
        self.assertIn("delapan", hasil[0]["teks"])
        # Dengan --semua, riwayat lama ikut muncul.
        self.assertEqual(len(self.g.cari("posting", semua=True)), 2)

    def test_riwayat_menelusuri_rantai(self):
        a = self.g.tambah("Versi satu")
        b = self.g.ganti(a["id"], "Versi dua")
        c = self.g.ganti(b["id"], "Versi tiga")
        rantai = self.g.riwayat(c["id"])
        self.assertEqual([m["teks"] for m in rantai],
                         ["Versi satu", "Versi dua", "Versi tiga"])
        # Menelusuri dari yang tertua memberi rantai yang sama.
        self.assertEqual(len(self.g.riwayat(a["id"])), 3)

    def test_ganti_id_tidak_ada(self):
        with self.assertRaises(KeyError):
            self.g.ganti("tidakada", "apa pun")

    def test_statistik(self):
        a = self.g.tambah("Satu")
        self.g.ganti(a["id"], "Satu revisi")
        s = self.g.statistik()
        self.assertEqual(s["total"], 2)
        self.assertEqual(s["aktif"], 1)
        self.assertEqual(s["digantikan"], 1)


class TesEkstrak(unittest.TestCase):
    def test_kenali_keputusan_dan_preferensi(self):
        teks = ("Hari ini saya putuskan pindah jadwal ke Rabu. "
                "Saya suka kopi tubruk tanpa gula. Cuaca sedang cerah.")
        hasil = ekstrak(teks, tanggal=date(2026, 12, 1))
        jenis = [k["jenis"] for k in hasil]
        self.assertIn("keputusan", jenis)
        self.assertIn("preferensi", jenis)
        self.assertEqual(len(hasil), 2)  # kalimat cuaca tidak dikenali

    def test_kenali_aturan(self):
        hasil = ekstrak("Jangan posting sebelum cek fakta.")
        self.assertEqual(hasil[0]["jenis"], "aturan")

    def test_tanggal_konteks_hari_ini(self):
        hasil = ekstrak("Aku mau mulai diet hari ini.",
                        tanggal=date(2026, 12, 1))
        self.assertEqual(hasil[0]["tanggal_konteks"], "2026-12-01")


if __name__ == "__main__":
    unittest.main()
