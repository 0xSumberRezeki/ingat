"""Antarmuka baris perintah Ingat.

Contoh:
    ingat tambah "Saya suka kopi tubruk tanpa gula" --tag preferensi
    ingat cari "kopi"
    ingat ganti <id> "Saya tidak lagi minum kopi"
    ingat riwayat <id>
    ingat ekstrak "Hari ini saya putuskan berhenti merokok. Saya suka teh."
    ingat ekstrak --simpan "Aku mau pindah ke Bandung bulan depan."
    ingat statistik

Folder data dipilih lewat --dir atau variabel lingkungan INGAT_DIR
(default ~/.ingat/). Tidak ada akun, tidak ada API key, tidak ada jaringan.
"""

from __future__ import annotations

import argparse
import sys

from .ekstrak import ekstrak as _ekstrak
from .inti import GudangMemori


def _tampil(m: dict, indent: str = "") -> None:
    tag = f" [tag: {', '.join(m['tag'])}]" if m["tag"] else ""
    print(f"{indent}[{m['id']}] ({m['status']}, {m['dibuat_pada']}){tag}")
    print(f"{indent}  {m['teks']}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="ingat", description="Memori lokal-first untuk agen AI."
    )
    parser.add_argument(
        "--dir",
        default=None,
        help="folder data (default: $INGAT_DIR atau ~/.ingat/)",
    )
    sub = parser.add_subparsers(dest="perintah", required=True)

    p = sub.add_parser("tambah", help="tambah memori baru")
    p.add_argument("teks")
    p.add_argument("--tag", action="append", default=[], help="tag (boleh berulang)")

    p = sub.add_parser("cari", help="cari memori (default: hanya yang aktif)")
    p.add_argument("kata_kunci")
    p.add_argument("--semua", action="store_true", help="sertakan riwayat lama")
    p.add_argument("--batas", type=int, default=10)

    p = sub.add_parser("daftar", help="daftar memori")
    p.add_argument("--semua", action="store_true", help="sertakan yang digantikan")

    p = sub.add_parser("ganti", help="ganti memori tanpa menghapus sejarahnya")
    p.add_argument("id")
    p.add_argument("teks_baru")

    p = sub.add_parser("riwayat", help="telusuri rantai riwayat sebuah memori")
    p.add_argument("id")

    p = sub.add_parser("ekstrak", help="ekstrak kandidat memori dari teks Indonesia")
    p.add_argument("teks")
    p.add_argument(
        "--simpan", action="store_true", help="simpan kandidat sebagai memori"
    )

    sub.add_parser("statistik", help="ringkasan isi gudang memori")

    args = parser.parse_args(argv)

    try:
        gudang = GudangMemori(args.dir)
        if args.perintah == "tambah":
            m = gudang.tambah(args.teks, tag=args.tag)
            print("Tersimpan:")
            _tampil(m)
        elif args.perintah == "cari":
            hasil = gudang.cari(args.kata_kunci, semua=args.semua, batas=args.batas)
            if not hasil:
                print("Tidak ada memori yang cocok.")
            for m in hasil:
                _tampil(m)
        elif args.perintah == "daftar":
            hasil = gudang.daftar(semua=args.semua)
            if not hasil:
                print("Gudang masih kosong.")
            for m in hasil:
                _tampil(m)
        elif args.perintah == "ganti":
            baru = gudang.ganti(args.id, args.teks_baru)
            print(f"Memori {args.id} digantikan (riwayatnya tetap tersimpan). Baru:")
            _tampil(baru)
        elif args.perintah == "riwayat":
            for i, m in enumerate(gudang.riwayat(args.id)):
                penanda = "-> " if i else ""
                _tampil(m, indent=penanda)
        elif args.perintah == "ekstrak":
            kandidat = _ekstrak(args.teks)
            if not kandidat:
                print("Tidak ada kandidat memori yang dikenali.")
            for k in kandidat:
                print(f"- ({k['jenis']}) {k['teks']}")
                if args.simpan:
                    m = gudang.tambah(k["teks"], tag=k["tag"])
                    print(f"  tersimpan sebagai [{m['id']}]")
        elif args.perintah == "statistik":
            for kunci, nilai in gudang.statistik().items():
                print(f"{kunci}: {nilai}")
    except (KeyError, ValueError, OSError) as e:
        print(f"Kesalahan: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
