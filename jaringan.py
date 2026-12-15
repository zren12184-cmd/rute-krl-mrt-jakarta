"""Model jaringan KRL + MRT Jakarta sebagai graf berbobot, lengkap dengan
pencari rute (algoritma Dijkstra yang ditulis sendiri).

Pemodelan graf G = (V, E, w):
  * V  : pasangan (stasiun, garis). Stasiun transit punya beberapa simpul,
         satu per garis, sehingga biaya pindah garis bisa dimodelkan.
  * E  : sisi "naik"    -> dua stasiun bersebelahan pada garis yang sama
         sisi "transit" -> pindah garis di stasiun yang sama (atau jalan kaki
                           antar stasiun yang berdekatan, mis. Sudirman-Dukuh Atas)
  * w  : vektor (menit, jumlah_transit, jumlah_perhentian)
         Mode rute hanya mengubah urutan prioritas komponen vektor ini
         (perbandingan leksikografis), jadi satu algoritma melayani semua mode.
"""
from __future__ import annotations

import csv
import difflib
import heapq
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

FOLDER = Path(__file__).resolve().parent

# Indeks komponen bobot (menit, transit, perhentian) menurut prioritas tiap mode.
URUTAN_MODE = {
    "tercepat": (0, 1, 2),
    "sedikit_transit": (1, 0, 2),
    "sedikit_perhentian": (2, 0, 1),
}

Node = tuple  # (nama_stasiun, id_garis)


class DataError(Exception):
    """Data CSV tidak konsisten."""


@dataclass
class Langkah:
    jenis: str          # "naik" atau "transit"
    garis: str          # id garis (untuk transit: garis tujuan)
    stasiun: list       # urutan stasiun (untuk transit: [asal, tujuan])
    menit: int


@dataclass
class Rute:
    asal: str
    tujuan: str
    mode: str
    simpul: list
    menit: int
    transit: int
    perhentian: int
    langkah: list


class Jaringan:
    def __init__(self, folder: Path = FOLDER):
        self.garis: dict = {}
        self.koordinat: dict = {}
        self.adj: dict = defaultdict(list)
        self.simpul_stasiun: dict = defaultdict(set)
        self._muat(Path(folder))

    # ------------------------------------------------------------ memuat data
    def _muat(self, folder: Path) -> None:
        with open(folder / "stations.csv", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                self.koordinat[r["station"]] = (float(r["lat"]), float(r["lon"]))

        segmen = defaultdict(list)
        with open(folder / "lines.csv", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                self.garis.setdefault(
                    r["line_id"],
                    {"nama": r["line_name"], "warna": r["color"], "moda": r["mode"]},
                )
                segmen[(r["line_id"], r["segment"])].append(
                    (int(r["seq"]), r["station"], int(r["minutes_from_prev"]))
                )

        for (gid, nama_segmen), baris in segmen.items():
            baris.sort()
            for _, st, _ in baris:
                if st not in self.koordinat:
                    raise DataError(f"Stasiun '{st}' tidak ada di stations.csv")
                self.simpul_stasiun[st].add((st, gid))
            for (_, a, _), (_, b, menit) in zip(baris, baris[1:]):
                if menit <= 0:
                    raise DataError(f"Waktu tempuh {a}->{b} ({gid}) harus > 0")
                self._tambah_sisi((a, gid), (b, gid), (menit, 0, 1), "naik")

        with open(folder / "transfers.csv", encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                u = (r["station_a"], r["line_a"])
                v = (r["station_b"], r["line_b"])
                for n in (u, v):
                    if n[0] not in self.simpul_stasiun or n not in self.simpul_stasiun[n[0]]:
                        raise DataError(f"Simpul transit {n} tidak ada di lines.csv")
                self._tambah_sisi(u, v, (int(r["minutes"]), 1, 0), "transit")

    def _tambah_sisi(self, u: Node, v: Node, w: tuple, jenis: str) -> None:
        self.adj[u].append((v, w, jenis))
        self.adj[v].append((u, w, jenis))

    # ----------------------------------------------------------------- bantuan
    def daftar_stasiun(self) -> list:
        return sorted(self.simpul_stasiun)

    def info(self) -> dict:
        sisi_naik = sum(1 for u in self.adj for _, _, j in self.adj[u] if j == "naik") // 2
        sisi_transit = sum(1 for u in self.adj for _, _, j in self.adj[u] if j == "transit") // 2
        return {
            "stasiun": len(self.simpul_stasiun),
            "simpul": len(self.adj),
            "sisi_naik": sisi_naik,
            "sisi_transit": sisi_transit,
            "garis": len(self.garis),
        }

    def cocokkan(self, nama: str) -> str:
        """Cocokkan input pengguna ke nama stasiun (tidak peka huruf besar/kecil)."""
        kecil = {s.lower(): s for s in self.simpul_stasiun}
        kunci = nama.strip().lower()
        if kunci in kecil:
            return kecil[kunci]
        mengandung = [s for k, s in kecil.items() if kunci in k]
        if len(mengandung) == 1:
            return mengandung[0]
        saran = mengandung[:5] or [
            kecil[k] for k in difflib.get_close_matches(kunci, kecil, n=3, cutoff=0.5)
        ]
        petunjuk = f" Maksud Anda: {', '.join(saran)}?" if saran else ""
        raise KeyError(f"Stasiun '{nama}' tidak ditemukan.{petunjuk}")

    # ---------------------------------------------------------------- Dijkstra
    def cari_rute(self, asal: str, tujuan: str, mode: str = "tercepat",
                  jejak: list | None = None) -> Rute:
        """Cari rute terbaik. Jika `jejak` berupa list kosong, tiap iterasi Dijkstra
        direkam ke dalamnya (untuk visualisasi langkah demi langkah)."""
        if mode not in URUTAN_MODE:
            raise ValueError(f"Mode harus salah satu dari {list(URUTAN_MODE)}")
        asal, tujuan = self.cocokkan(asal), self.cocokkan(tujuan)
        if asal == tujuan:
            raise ValueError("Stasiun asal dan tujuan sama.")

        urut = URUTAN_MODE[mode]

        def kunci(w: tuple) -> tuple:
            return tuple(w[i] for i in urut)

        target = self.simpul_stasiun[tujuan]
        jarak: dict = {}
        induk: dict = {}
        antrean: list = []
        for n in sorted(self.simpul_stasiun[asal]):  # naik di garis mana pun tanpa biaya
            jarak[n] = (0, 0, 0)
            induk[n] = None
            heapq.heappush(antrean, (kunci(jarak[n]), n))

        selesai: set = set()
        akhir = None
        while antrean:
            _, u = heapq.heappop(antrean)
            if u in selesai:
                continue
            selesai.add(u)
            if u in target:
                akhir = u
                if jejak is not None:
                    jejak.append({"sekarang": u, "selesai": set(selesai), "diperbarui": [],
                                  "jarak": {n: d[0] for n, d in jarak.items()}})
                break
            du = jarak[u]
            diperbarui: list = []
            for v, w, _ in self.adj[u]:
                if v in selesai:
                    continue
                nw = (du[0] + w[0], du[1] + w[1], du[2] + w[2])
                if v not in jarak or kunci(nw) < kunci(jarak[v]):
                    jarak[v] = nw
                    induk[v] = u
                    heapq.heappush(antrean, (kunci(nw), v))
                    diperbarui.append(v)
            if jejak is not None:
                jejak.append({"sekarang": u, "selesai": set(selesai), "diperbarui": diperbarui,
                              "jarak": {n: d[0] for n, d in jarak.items()}})

        if akhir is None:
            raise ValueError(f"Tidak ada rute dari {asal} ke {tujuan}.")

        jalur = []
        n = akhir
        while n is not None:
            jalur.append(n)
            n = induk[n]
        jalur.reverse()
        return self._susun(asal, tujuan, mode, jalur, jarak[akhir])

    def _bobot(self, u: Node, v: Node) -> tuple:
        kandidat = [(w, j) for x, w, j in self.adj[u] if x == v]
        return min(kandidat, key=lambda t: t[0][0])

    def _susun(self, asal, tujuan, mode, jalur, total) -> Rute:
        langkah: list = []
        for a, b in zip(jalur, jalur[1:]):
            w, jenis = self._bobot(a, b)
            if jenis == "naik":
                if langkah and langkah[-1].jenis == "naik" and langkah[-1].garis == a[1]:
                    langkah[-1].stasiun.append(b[0])
                    langkah[-1].menit += w[0]
                else:
                    langkah.append(Langkah("naik", a[1], [a[0], b[0]], w[0]))
            else:
                langkah.append(Langkah("transit", b[1], [a[0], b[0]], w[0]))
        return Rute(asal, tujuan, mode, jalur, total[0], total[1], total[2], langkah)

    # ------------------------------------------------------------------ tampil
    def format_teks(self, r: Rute) -> str:
        judul_mode = r.mode.replace("_", " ")
        baris = [
            f"Rute {r.asal} -> {r.tujuan}  [{judul_mode}]",
            f"Total: {r.menit} menit | {r.transit} kali transit | {r.perhentian} perhentian",
            "",
        ]
        no = 1
        for lg in r.langkah:
            info = self.garis[lg.garis]
            if lg.jenis == "naik":
                hop = len(lg.stasiun) - 1
                baris.append(
                    f"{no}. Naik {info['nama']} ({info['moda']}): "
                    f"{lg.stasiun[0]} -> {lg.stasiun[-1]}  ({hop} perhentian, {lg.menit} menit)"
                )
                if hop > 1:
                    baris.append(f"     lewat: {', '.join(lg.stasiun[1:-1])}")
            else:
                asal, tujuan = lg.stasiun
                if asal == tujuan:
                    baris.append(f"{no}. Pindah ke {info['nama']} di {asal}  (~{lg.menit} menit)")
                else:
                    baris.append(
                        f"{no}. Jalan kaki {asal} -> {tujuan}, lanjut {info['nama']}  (~{lg.menit} menit)"
                    )
            no += 1
        return "\n".join(baris)
