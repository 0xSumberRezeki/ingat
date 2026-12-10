"""Tes reproduksi & regresi perbaikan audit Ember (10 Des 2026).

Setiap kelas memetakan satu butir usulan perbaikan laporan audit
(lab-uji-actions/audit-ember-10des): tes ditulis dulu dan GAGAL pada
kode lama, lalu hijau sesudah perbaikan.

Jalankan:  python3 -m unittest discover -s tests -v
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ingat import GudangMemori
from ingat.cli import main as cli_main


class DasarTemp(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()


class TesAtomikDanMuatToleran(DasarTemp):
    """Butir 1 (B2+B3): simpan atomik, muat toleran baris rusak."""

    def test_baris_rusak_dikarantina_bukan_crash(self):
        g = GudangMemori(self.folder)
        g.tambah("Fakta sah satu")
        g.tambah("Fakta sah dua")
        # Simulasikan berkas terpotong di baris terakhir (crash saat simpan).
        with open(g.berkas_data, "a", encoding="utf-8") as f:
            f.write('{"id": "terpot')
        g2 = GudangMemori(self.folder)  # tidak boleh melempar
        self.assertEqual(len(g2.daftar()), 2)
        self.assertEqual(g2.baris_rusak, 1)

    def test_simpan_atomik_tidak_meninggalkan_temp(self):
        g = GudangMemori(self.folder)
        g.tambah("Satu")
        g.tambah("Dua")
        sisa = [p.name for p in self.folder.iterdir() if p.suffix == ".tmp"]
        self.assertEqual(sisa, [])
        # Data tetap utuh dan terbaca instans baru (format lama kompatibel).
        self.assertEqual(len(GudangMemori(self.folder).daftar()), 2)


class TesDuaPenulis(DasarTemp):
    """Butir 2 (B1): anti last-writer-wins dua instans."""

    def test_dua_instans_tidak_saling_menghapus(self):
        a = GudangMemori(self.folder)
        b = GudangMemori(self.folder)
        a.tambah("dari proses A")
        b.tambah("dari proses B")
        teks = sorted(m["teks"] for m in GudangMemori(self.folder).daftar())
        self.assertEqual(teks, ["dari proses A", "dari proses B"])


class TesSalinanDefensif(DasarTemp):
    """Butir 3 (B4): dict yang dikembalikan adalah salinan dalam."""

    def test_mutasi_pemanggil_tidak_ikut_tersimpan(self):
        g = GudangMemori(self.folder)
        m = g.tambah("Teks asli", tag=["awal"])
        m["teks"] = "DIUBAH PEMANGGIL"
        m["status"] = "digantikan"
        m["tag"].append("suntikan")
        g.tambah("Pemicu simpan berikutnya")
        segar = GudangMemori(self.folder).ambil(m["id"])
        self.assertEqual(segar["teks"], "Teks asli")
        self.assertEqual(segar["status"], "aktif")
        self.assertEqual(segar["tag"], ["awal"])

    def test_daftar_dan_cari_juga_salinan(self):
        g = GudangMemori(self.folder)
        g.tambah("Kopi tubruk")
        g.daftar()[0]["teks"] = "RUSAK"
        g.cari("kopi")[0]["teks"] = "RUSAK"
        self.assertEqual(g.daftar()[0]["teks"], "Kopi tubruk")


class TesGantiValidasi(DasarTemp):
    """Butir 4 (B5): validasi ganti + tidak divergen saat simpan gagal."""

    def test_ganti_teks_kosong_ditolak(self):
        g = GudangMemori(self.folder)
        lama = g.tambah("Fakta lama")
        with self.assertRaises(ValueError):
            g.ganti(lama["id"], "   ")
        self.assertEqual(g.ambil(lama["id"])["status"], "aktif")

    def test_ganti_simpan_gagal_tidak_divergen(self):
        g = GudangMemori(self.folder)
        lama = g.tambah("Fakta lama")
        with (
            mock.patch.object(
                GudangMemori, "_simpan", side_effect=OSError("disk penuh")
            ),
            self.assertRaises(OSError),
        ):
            g.ganti(lama["id"], "Fakta baru")
        # State in-memory harus sama dengan disk: lama tetap aktif.
        self.assertEqual(g.ambil(lama["id"])["status"], "aktif")
        self.assertEqual(len(g.daftar(semua=True)), 1)

    def test_tambah_simpan_gagal_tidak_divergen(self):
        g = GudangMemori(self.folder)
        with (
            mock.patch.object(
                GudangMemori, "_simpan", side_effect=OSError("disk penuh")
            ),
            self.assertRaises(OSError),
        ):
            g.tambah("Tidak jadi tersimpan")
        self.assertEqual(g.daftar(semua=True), [])


class TesCliKonstruksi(DasarTemp):
    """Butir 5 (B9): CLI menampung kegagalan konstruksi tanpa traceback."""

    def test_folder_tidak_bisa_dibuat_exit_non_nol(self):
        berkas = self.folder / "bukan-folder"
        berkas.write_text("x", encoding="utf-8")
        kode = cli_main(["--dir", str(berkas / "anak"), "daftar"])
        self.assertNotEqual(kode, 0)

    def test_data_rusak_cli_tetap_jalan(self):
        g = GudangMemori(self.folder)
        g.tambah("Fakta sah")
        with open(g.berkas_data, "a", encoding="utf-8") as f:
            f.write('{"id": "terpot')
        kode = cli_main(["--dir", str(self.folder), "daftar"])
        self.assertEqual(kode, 0)


class TesRiwayatTahanRusak(DasarTemp):
    """Butir 6 (B6): riwayat berhenti rapi pada id hilang & siklus."""

    def _tulis_mentah(self, baris):
        (self.folder / "memori.jsonl").write_text(
            "\n".join(json.dumps(b) for b in baris) + "\n", encoding="utf-8"
        )

    def _memori(self, id_, menggantikan=None, digantikan_oleh=None):
        return {
            "id": id_,
            "teks": f"teks {id_}",
            "dibuat_pada": "2026-12-10T00:00:00+08:00",
            "status": "aktif",
            "menggantikan": menggantikan,
            "digantikan_oleh": digantikan_oleh,
            "tag": [],
        }

    def test_leluhur_hilang_berhenti_rapi(self):
        self._tulis_mentah([self._memori("aaaa", menggantikan="hilang")])
        g = GudangMemori(self.folder)
        self.assertEqual([m["id"] for m in g.riwayat("aaaa")], ["aaaa"])

    def test_siklus_tidak_loop_selamanya(self):
        self._tulis_mentah(
            [
                self._memori("aaaa", menggantikan="bbbb", digantikan_oleh="bbbb"),
                self._memori("bbbb", menggantikan="aaaa", digantikan_oleh="aaaa"),
            ]
        )
        g = GudangMemori(self.folder)
        rantai = g.riwayat("aaaa")  # harus berhenti, bukan loop
        self.assertLessEqual(len(rantai), 2)


class TesBatas(DasarTemp):
    """Butir 7 (B7): batas < 1 ditolak."""

    def test_batas_nol_dan_negatif_ditolak(self):
        g = GudangMemori(self.folder)
        g.tambah("Satu kopi")
        with self.assertRaises(ValueError):
            g.cari("", batas=0)
        with self.assertRaises(ValueError):
            g.cari("kopi", batas=-1)


class TesIdPanjang(DasarTemp):
    """Butir 8 (B8): id 12 heksadesimal (48-bit)."""

    def test_id_12_karakter(self):
        g = GudangMemori(self.folder)
        m = g.tambah("Id baru")
        self.assertEqual(len(m["id"]), 12)


class TesTokenTag(DasarTemp):
    """Butir 9 (B10): tag multi-kata cocok per token."""

    def test_tag_multi_kata_ketemu(self):
        g = GudangMemori(self.folder)
        g.tambah("Minuman pagi", tag=["kopi tubruk"])
        hasil = g.cari("kopi")
        self.assertEqual(len(hasil), 1)


if __name__ == "__main__":
    unittest.main()
