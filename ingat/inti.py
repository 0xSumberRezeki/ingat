"""Inti Ingat: gudang memori lokal berbasis file.

Penyimpanan:
- ``memori.jsonl`` — satu memori per baris (JSON), urut kronologis.
- ``indeks.json``  — indeks sederhana (daftar id aktif + hitungan status)
  yang dibangun ulang setiap penyimpanan.

Tidak ada panggilan jaringan, tidak ada telemetri, tidak ada dependensi
di luar pustaka standar Python.
"""

from __future__ import annotations

import json
import os
import re
import uuid
from datetime import datetime
from pathlib import Path


def _sekarang() -> str:
    """Cap waktu lokal dalam format ISO 8601 (detik)."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def folder_default() -> Path:
    """Folder data: $INGAT_DIR bila diatur, selain itu ~/.ingat/."""
    env = os.environ.get("INGAT_DIR")
    if env:
        return Path(env).expanduser()
    return Path.home() / ".ingat"


def _token(teks: str) -> list[str]:
    return re.findall(r"[a-zA-Z0-9]+", teks.lower())


class GudangMemori:
    """Gudang memori persisten dengan penalaran temporal sederhana.

    Setiap memori adalah dict:
        {id, teks, dibuat_pada, status: "aktif"|"digantikan",
         menggantikan: id|None, digantikan_oleh: id|None, tag: [str]}

    Prinsip temporal: fakta TIDAK pernah ditimpa atau dihapus.
    Mengganti fakta menandai fakta lama sebagai "digantikan" dan
    mengaitkannya dua arah dengan fakta baru, sehingga riwayat
    keputusan bisa ditelusuri kapan pun.
    """

    def __init__(self, folder: str | Path | None = None):
        self.folder = Path(folder).expanduser() if folder else folder_default()
        self.folder.mkdir(parents=True, exist_ok=True)
        self.berkas_data = self.folder / "memori.jsonl"
        self.berkas_indeks = self.folder / "indeks.json"
        self._memori: list[dict] = []
        self._muat()

    # ---------- penyimpanan ----------

    def _muat(self) -> None:
        self._memori = []
        if self.berkas_data.exists():
            for baris in self.berkas_data.read_text(encoding="utf-8").splitlines():
                baris = baris.strip()
                if baris:
                    self._memori.append(json.loads(baris))

    def _simpan(self) -> None:
        isi = "\n".join(json.dumps(m, ensure_ascii=False) for m in self._memori)
        self.berkas_data.write_text(isi + ("\n" if isi else ""), encoding="utf-8")
        indeks = {
            "versi": 1,
            "jumlah": len(self._memori),
            "id_aktif": [m["id"] for m in self._memori if m["status"] == "aktif"],
            "jumlah_digantikan": sum(
                1 for m in self._memori if m["status"] == "digantikan"
            ),
        }
        self.berkas_indeks.write_text(
            json.dumps(indeks, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def _id_baru(self) -> str:
        ada = {m["id"] for m in self._memori}
        while True:
            kandidat = uuid.uuid4().hex[:8]
            if kandidat not in ada:
                return kandidat

    # ---------- operasi dasar ----------

    def tambah(self, teks: str, tag: list[str] | None = None) -> dict:
        """Tambahkan memori aktif baru dan kembalikan dict-nya."""
        teks = teks.strip()
        if not teks:
            raise ValueError("teks memori tidak boleh kosong")
        memori = {
            "id": self._id_baru(),
            "teks": teks,
            "dibuat_pada": _sekarang(),
            "status": "aktif",
            "menggantikan": None,
            "digantikan_oleh": None,
            "tag": list(tag or []),
        }
        self._memori.append(memori)
        self._simpan()
        return memori

    def ambil(self, id_memori: str) -> dict | None:
        """Ambil satu memori berdasarkan id (termasuk yang digantikan)."""
        for m in self._memori:
            if m["id"] == id_memori:
                return m
        return None

    def daftar(self, semua: bool = False) -> list[dict]:
        """Daftar memori kronologis; default hanya yang aktif."""
        if semua:
            return list(self._memori)
        return [m for m in self._memori if m["status"] == "aktif"]

    # ---------- penalaran temporal ----------

    def ganti(self, id_lama: str, teks_baru: str, tag: list[str] | None = None) -> dict:
        """Ganti sebuah memori TANPA menimpa sejarahnya.

        Memori lama ditandai "digantikan"; memori baru berstatus "aktif"
        dan terhubung dua arah (menggantikan <-> digantikan_oleh).
        Mengembalikan memori baru.
        """
        lama = self.ambil(id_lama)
        if lama is None:
            raise KeyError(f"memori {id_lama} tidak ditemukan")
        if lama["status"] != "aktif":
            raise ValueError(f"memori {id_lama} sudah digantikan sebelumnya")
        baru = {
            "id": self._id_baru(),
            "teks": teks_baru.strip(),
            "dibuat_pada": _sekarang(),
            "status": "aktif",
            "menggantikan": lama["id"],
            "digantikan_oleh": None,
            "tag": list(tag if tag is not None else lama["tag"]),
        }
        lama["status"] = "digantikan"
        lama["digantikan_oleh"] = baru["id"]
        self._memori.append(baru)
        self._simpan()
        return baru

    def riwayat(self, id_memori: str) -> list[dict]:
        """Telusuri rantai riwayat sebuah memori, dari tertua ke terbaru."""
        titik = self.ambil(id_memori)
        if titik is None:
            raise KeyError(f"memori {id_memori} tidak ditemukan")
        # Mundur ke leluhur tertua.
        while titik["menggantikan"]:
            titik = self.ambil(titik["menggantikan"])
        # Maju mengikuti rantai sampai yang terbaru.
        rantai = []
        while titik is not None:
            rantai.append(titik)
            berikut = titik["digantikan_oleh"]
            titik = self.ambil(berikut) if berikut else None
        return rantai

    # ---------- pencarian ----------

    def cari(
        self, kata_kunci: str, semua: bool = False, batas: int = 10
    ) -> list[dict]:
        """Cari memori dengan skor kata kunci sederhana dan deterministik.

        Skor = jumlah kemunculan kata kunci di teks + 3 per tag yang cocok.
        Default hanya memori AKTIF (keputusan terbaru); ``semua=True``
        menyertakan yang sudah digantikan. Urutan: skor menurun, lalu
        yang paling baru.
        """
        kata = _token(kata_kunci)
        if not kata:
            return self.daftar(semua=semua)[-batas:]
        hasil: list[tuple[int, int, dict]] = []
        for urutan, m in enumerate(self._memori):
            if not semua and m["status"] != "aktif":
                continue
            teks_token = _token(m["teks"])
            skor = sum(teks_token.count(k) for k in kata)
            tag_bawah = [t.lower() for t in m["tag"]]
            skor += 3 * sum(1 for k in kata if k in tag_bawah)
            if skor > 0:
                hasil.append((skor, urutan, m))
        hasil.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return [m for _, _, m in hasil[:batas]]

    # ---------- statistik ----------

    def statistik(self) -> dict:
        return {
            "folder": str(self.folder),
            "total": len(self._memori),
            "aktif": sum(1 for m in self._memori if m["status"] == "aktif"),
            "digantikan": sum(
                1 for m in self._memori if m["status"] == "digantikan"
            ),
            "rantai_riwayat": sum(
                1 for m in self._memori if m["menggantikan"] is not None
            ),
        }
