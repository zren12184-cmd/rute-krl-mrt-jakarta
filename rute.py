"""Pencari rute KRL + MRT Jakarta (proyek Matematika Diskrit - Teori Graf).

Contoh:
    python rute.py "Bogor" "Bundaran HI"
    python rute.py "Tangerang" "Cikarang" --semua-mode --peta rute.png
    python rute.py --daftar
    python rute.py            (mode interaktif)
"""
from __future__ import annotations

import argparse
import sys

from jaringan import URUTAN_MODE, Jaringan


def main() -> int:
    p = argparse.ArgumentParser(description="Pencari rute terpendek KRL + MRT Jakarta")
    p.add_argument("asal", nargs="?", help="stasiun asal")
    p.add_argument("tujuan", nargs="?", help="stasiun tujuan")
    p.add_argument("-m", "--mode", choices=list(URUTAN_MODE), default="tercepat")
    p.add_argument("--semua-mode", action="store_true", help="bandingkan semua mode rute")
    p.add_argument("--peta", metavar="FILE.png", help="simpan gambar peta rute")
    p.add_argument("--html", metavar="FILE.html", help="simpan peta interaktif (butuh folium)")
    p.add_argument("--daftar", action="store_true", help="tampilkan daftar stasiun")
    p.add_argument("--info", action="store_true", help="statistik graf")
    a = p.parse_args()

    jar = Jaringan()

    if a.daftar:
        print("\n".join(jar.daftar_stasiun()))
        return 0
    if a.info:
        for k, v in jar.info().items():
            print(f"{k:>13}: {v}")
        return 0

    asal = a.asal or input("Stasiun asal   : ")
    tujuan = a.tujuan or input("Stasiun tujuan : ")

    try:
        modes = list(URUTAN_MODE) if a.semua_mode else [a.mode]
        hasil = [jar.cari_rute(asal, tujuan, m) for m in modes]
    except (KeyError, ValueError) as e:
        print(f"Error: {e.args[0]}", file=sys.stderr)
        return 1

    for r in hasil:
        print(jar.format_teks(r), end="\n\n")

    utama = hasil[0]
    if a.peta:
        from peta import gambar
        print("Peta disimpan:", gambar(jar, utama, a.peta))
    if a.html:
        from peta import peta_interaktif
        print("Peta interaktif disimpan:", peta_interaktif(jar, utama, a.html))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
