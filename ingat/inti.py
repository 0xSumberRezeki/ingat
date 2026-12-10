"""Inti Ingat: gudang memori lokal berbasis file.

Penyimpanan:
- ``memori.jsonl`` — satu memori per baris (JSON), urut kronologis.
- ``indeks.json``  — indeks sederhana (daftar id aktif + hitungan status)
  yang dibangun ulang setiap penyimpanan.

Tidak ada panggilan jaringan, tidak ada telemetri, tidak ada dependensi
di luar pustaka standar Python.
"""

from __future__ import annotations

import copy
import json
import os
import re
import uuid
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

try:
    import fcntl
except ImportError:  # pragma: no cover - platform non-POSIX
    fcntl = None  # type: ignore[assignment]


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
        self.berkas_kunci = self.folder / ".kunci"
        self._memori: list[dict] = []
        #: Jumlah baris rusak yang dikarantina pada pemuatan terakhir.
        self.baris_rusak = 0
        self._muat()

    # ---------- penyimpanan ----------

    def _muat(self) -> None:
        """Muat dari disk; baris rusak dikarantina, bukan menggagalkan gudang."""
        self._memori = []
        self.baris_rusak = 0
        if self.berkas_data.exists():
            for baris in self.berkas_data.read_text(encoding="utf-8").splitlines():
                baris = baris.strip()
                if not baris:
                    continue
                try:
                    data = json.loads(baris)
                except json.JSONDecodeError:
                    self.baris_rusak += 1
                    continue
                if not isinstance(data, dict) or "id" not in data:
                    self.baris_rusak += 1
                    continue
                self._memori.append(data)

    def _tulis_atomik(self, tujuan: Path, isi: str) -> None:
        """Tulis lewat berkas temp satu folder + fsync + os.replace."""
        temp = tujuan.with_name(tujuan.name + ".tmp")
        with open(temp, "w", encoding="utf-8") as f:
            f.write(isi)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temp, tujuan)
        # Fsync folder agar rename awet melewati mati listrik (best-effort).
        try:
            fd = os.open(self.folder, os.O_DIRECTORY)
        except (AttributeError, OSError):
            return
        try:
            os.fsync(fd)
        except OSError:
            pass
        finally:
            os.close(fd)

    def _simpan(self) -> None:
        isi = "\n".join(json.dumps(m, ensure_ascii=False) for m in self._memori)
        self._tulis_atomik(self.berkas_data, isi + ("\n" if isi else ""))
        indeks = {
            "versi": 1,
            "jumlah": len(self._memori),
            "id_aktif": [m["id"] for m in self._memori if m["status"] == "aktif"],
            "jumlah_digantikan": sum(
                1 for m in self._memori if m["status"] == "digantikan"
            ),
        }
        self._tulis_atomik(
            self.berkas_indeks,
            json.dumps(indeks, ensure_ascii=False, indent=2),
        )

    @contextmanager
    def _kunci(self):
        """Kunci eksklusif antar-proses selama baca-ubah-tulis.

        Mencegah last-writer-wins: penulis kedua menunggu, lalu memuat
        ulang keadaan terbaru sebelum mengubahnya.
        """
        if fcntl is None:  # pragma: no cover - platform non-POSIX
            yield
            return
        with open(self.berkas_kunci, "a+", encoding="utf-8") as berkas:
            fcntl.flock(berkas, fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(berkas, fcntl.LOCK_UN)

    def _id_baru(self) -> str:
        ada = {m["id"] for m in self._memori}
        while True:
            kandidat = uuid.uuid4().hex[:12]
            if kandidat not in ada:
                return kandidat

    def _ambil_internal(self, id_memori: str) -> dict | None:
        for m in self._memori:
            if m["id"] == id_memori:
                return m
        return None

    # ---------- operasi dasar ----------

    def tambah(self, teks: str, tag: list[str] | None = None) -> dict:
        """Tambahkan memori aktif baru dan kembalikan dict-nya."""
        teks = teks.strip()
        if not teks:
            raise ValueError("teks memori tidak boleh kosong")
        with self._kunci():
            self._muat()  # keadaan terbaru, anti last-writer-wins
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
            try:
                self._simpan()
            except BaseException:
                self._memori.remove(memori)  # jangan divergen dari disk
                raise
        return copy.deepcopy(memori)

    def ambil(self, id_memori: str) -> dict | None:
        """Ambil satu memori berdasarkan id (termasuk yang digantikan)."""
        m = self._ambil_internal(id_memori)
        return copy.deepcopy(m) if m is not None else None

    def daftar(self, semua: bool = False) -> list[dict]:
        """Daftar memori kronologis; default hanya yang aktif."""
        if semua:
            return copy.deepcopy(self._memori)
        return copy.deepcopy([m for m in self._memori if m["status"] == "aktif"])

    # ---------- penalaran temporal ----------

    def ganti(self, id_lama: str, teks_baru: str, tag: list[str] | None = None) -> dict:
        """Ganti sebuah memori TANPA menimpa sejarahnya.

        Memori lama ditandai "digantikan"; memori baru berstatus "aktif"
        dan terhubung dua arah (menggantikan <-> digantikan_oleh).
        Mengembalikan memori baru.
        """
        teks_baru = teks_baru.strip()
        if not teks_baru:
            raise ValueError("teks memori tidak boleh kosong")
        with self._kunci():
            self._muat()  # keadaan terbaru, anti last-writer-wins
            lama = self._ambil_internal(id_lama)
            if lama is None:
                raise KeyError(f"memori {id_lama} tidak ditemukan")
            if lama["status"] != "aktif":
                raise ValueError(f"memori {id_lama} sudah digantikan sebelumnya")
            baru = {
                "id": self._id_baru(),
                "teks": teks_baru,
                "dibuat_pada": _sekarang(),
                "status": "aktif",
                "menggantikan": lama["id"],
                "digantikan_oleh": None,
                "tag": list(tag if tag is not None else lama["tag"]),
            }
            status_sebelum = lama["status"]
            kaitan_sebelum = lama["digantikan_oleh"]
            lama["status"] = "digantikan"
            lama["digantikan_oleh"] = baru["id"]
            self._memori.append(baru)
            try:
                self._simpan()
            except BaseException:
                # Pulihkan state agar tidak divergen dari disk.
                self._memori.remove(baru)
                lama["status"] = status_sebelum
                lama["digantikan_oleh"] = kaitan_sebelum
                raise
        return copy.deepcopy(baru)

    def riwayat(self, id_memori: str) -> list[dict]:
        """Telusuri rantai riwayat sebuah memori, dari tertua ke terbaru."""
        titik = self._ambil_internal(id_memori)
        if titik is None:
            raise KeyError(f"memori {id_memori} tidak ditemukan")
        # Mundur ke leluhur tertua; berhenti rapi pada id hilang/siklus
        # (data setengah-tersimpan atau edit manual).
        terkunjungi = {titik["id"]}
        while titik.get("menggantikan"):
            leluhur = self._ambil_internal(titik["menggantikan"])
            if leluhur is None or leluhur["id"] in terkunjungi:
                break
            terkunjungi.add(leluhur["id"])
            titik = leluhur
        # Maju mengikuti rantai sampai yang terbaru.
        rantai = []
        terkunjungi = set()
        while titik is not None and titik["id"] not in terkunjungi:
            terkunjungi.add(titik["id"])
            rantai.append(copy.deepcopy(titik))
            berikut = titik.get("digantikan_oleh")
            titik = self._ambil_internal(berikut) if berikut else None
        return rantai

    # ---------- pencarian ----------

    def cari(self, kata_kunci: str, semua: bool = False, batas: int = 10) -> list[dict]:
        """Cari memori dengan skor kata kunci sederhana dan deterministik.

        Skor = jumlah kemunculan kata kunci di teks + 3 per tag yang cocok.
        Default hanya memori AKTIF (keputusan terbaru); ``semua=True``
        menyertakan yang sudah digantikan. Urutan: skor menurun, lalu
        yang paling baru.
        """
        if batas < 1:
            raise ValueError("batas harus >= 1")
        kata = _token(kata_kunci)
        if not kata:
            return self.daftar(semua=semua)[-batas:]
        hasil: list[tuple[int, int, dict]] = []
        for urutan, m in enumerate(self._memori):
            if not semua and m["status"] != "aktif":
                continue
            teks_token = _token(m["teks"])
            skor = sum(teks_token.count(k) for k in kata)
            # Tag dicocokkan per token: tag "kopi tubruk" cocok untuk
            # kata kunci "kopi".
            tag_token = {tok for t in m["tag"] for tok in _token(t)}
            skor += 3 * sum(1 for k in kata if k in tag_token)
            if skor > 0:
                hasil.append((skor, urutan, m))
        hasil.sort(key=lambda x: (x[0], x[1]), reverse=True)
        return [copy.deepcopy(m) for _, _, m in hasil[:batas]]

    # ---------- statistik ----------

    def statistik(self) -> dict:
        return {
            "folder": str(self.folder),
            "total": len(self._memori),
            "aktif": sum(1 for m in self._memori if m["status"] == "aktif"),
            "digantikan": sum(1 for m in self._memori if m["status"] == "digantikan"),
            "rantai_riwayat": sum(
                1 for m in self._memori if m["menggantikan"] is not None
            ),
            "baris_rusak": self.baris_rusak,
        }
