"""Ekstraksi kandidat memori dari teks Bahasa Indonesia (berbasis pola).

Jujur sejak awal: ini ekstraksi v0.1 berbasis pola kata (regex), BUKAN
model bahasa. Ia mengenali kalimat yang *kemungkinan* memuat preferensi,
keputusan, aturan, atau fakta dari penanda khas Bahasa Indonesia, lalu
mengembalikannya sebagai kandidat untuk ditinjau/disimpan pemanggil.
"""

from __future__ import annotations

import re
from datetime import date

# Urutan = prioritas: pola pertama yang cocok menentukan jenis kandidat.
_POLA: list[tuple[str, re.Pattern]] = [
    (
        "keputusan",
        re.compile(
            r"\b(putuskan|diputuskan|memutuskan|keputusannya|keputusan saya|"
            r"memilih untuk|jadinya|akhirnya kami|akhirnya saya)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "aturan",
        re.compile(
            r"\b(jangan|selalu|tidak lagi|tidak pernah|harus|wajib|dilarang)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "preferensi",
        re.compile(
            r"\b(saya suka|aku suka|saya tidak suka|aku tidak suka|"
            r"saya mau|aku mau|saya ingin|aku ingin|maunya|favorit saya|"
            r"lebih suka)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "fakta",
        re.compile(
            r"\b(adalah|tinggal di|bekerja di|bernama|namanya|umurnya|"
            r"lahir di|berasal dari)\b",
            re.IGNORECASE,
        ),
    ),
]

_PECAH_KALIMAT = re.compile(r"(?<=[.!?])\s+")


def ekstrak(teks: str, tanggal: date | None = None) -> list[dict]:
    """Ekstrak kandidat memori dari teks bebas Bahasa Indonesia.

    Mengembalikan list dict {teks, jenis, tag, tanggal_konteks}.
    ``tanggal_konteks`` terisi tanggal berjalan bila teks menyebut
    penanda relatif sederhana seperti "hari ini".
    """
    tanggal = tanggal or date.today()
    konteks = tanggal.isoformat() if "hari ini" in teks.lower() else None
    kandidat: list[dict] = []
    for kalimat in _PECAH_KALIMAT.split(teks.strip()):
        kalimat = kalimat.strip()
        if not kalimat:
            continue
        for jenis, pola in _POLA:
            if pola.search(kalimat):
                kandidat.append(
                    {
                        "teks": kalimat,
                        "jenis": jenis,
                        "tag": [jenis],
                        "tanggal_konteks": konteks,
                    }
                )
                break
    return kandidat
