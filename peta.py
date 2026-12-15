"""Visualisasi jaringan dan rute: gambar PNG (matplotlib) dan peta interaktif (folium)."""
from __future__ import annotations

import math

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

from jaringan import Jaringan, Rute


def _stasiun_transit(jar: Jaringan) -> set:
    hasil = set()
    for u, daftar in jar.adj.items():
        for v, _, jenis in daftar:
            if jenis == "transit":
                hasil.update((u[0], v[0]))
    return hasil


def gambar(jar: Jaringan, rute: Rute | None = None, file: str = "peta_jaringan.png") -> str:
    """Simpan peta jaringan (rute disorot jika ada) sebagai file gambar."""
    fig = buat_figur(jar, rute)
    fig.savefig(file, dpi=140)
    plt.close(fig)
    return file


def gambar_langkah(jar: Jaringan, foto: dict, rute: Rute | None = None, ukuran=(12, 8)):
    """Satu langkah Dijkstra: oranye = sedang diproses, hijau = final, biru = jarak diperbarui."""
    fig, ax = plt.subplots(figsize=ukuran)
    for u, daftar in jar.adj.items():
        for v, _, jenis in daftar:
            if jenis == "naik" and u < v:
                (la1, lo1), (la2, lo2) = jar.koordinat[u[0]], jar.koordinat[v[0]]
                ax.plot([lo1, lo2], [la1, la2], color=jar.garis[u[1]]["warna"], lw=1.4,
                        alpha=0.25, zorder=1)
    final = {n[0] for n in foto["selesai"]}
    baru = {n[0] for n in foto["diperbarui"]}
    for s, (la, lo) in jar.koordinat.items():
        if s == foto["sekarang"][0]:
            warna, ukuran_titik, z = "#f59e0b", 160, 5
        elif s in final:
            warna, ukuran_titik, z = "#34d399", 40, 3
        elif s in baru:
            warna, ukuran_titik, z = "#93c5fd", 40, 3
        else:
            warna, ukuran_titik, z = "#d1d5db", 22, 2
        ax.scatter([lo], [la], s=ukuran_titik, color=warna, edgecolor="#374151", linewidth=0.6, zorder=z)
    la, lo = jar.koordinat[foto["sekarang"][0]]
    ax.annotate(foto["sekarang"][0], (lo, la), xytext=(6, 6), textcoords="offset points",
                fontsize=9, fontweight="bold", zorder=7)
    if rute:
        for a, b in zip(rute.simpul, rute.simpul[1:]):
            (la1, lo1), (la2, lo2) = jar.koordinat[a[0]], jar.koordinat[b[0]]
            ax.plot([lo1, lo2], [la1, la2], color="#ef4444", lw=4, zorder=4,
                    ls="-" if a[1] == b[1] else "--")
    _atur_sumbu(jar, ax)
    fig.tight_layout()
    return fig


def _atur_sumbu(jar: Jaringan, ax) -> None:
    lat_tengah = sum(la for la, _ in jar.koordinat.values()) / len(jar.koordinat)
    ax.set_aspect(1 / math.cos(math.radians(lat_tengah)))
    ax.set_xlabel("Bujur")
    ax.set_ylabel("Lintang")
    ax.grid(alpha=0.15)


def buat_figur(jar: Jaringan, rute: Rute | None = None, ukuran=(16, 11)):
    """Gambar peta skematis berdasarkan koordinat. Rute (jika ada) disorot tebal."""
    fig, ax = plt.subplots(figsize=ukuran)
    redup = rute is not None

    for u, daftar in jar.adj.items():
        for v, _, jenis in daftar:
            if jenis != "naik" or u >= v:
                continue
            (la1, lo1), (la2, lo2) = jar.koordinat[u[0]], jar.koordinat[v[0]]
            ax.plot([lo1, lo2], [la1, la2], color=jar.garis[u[1]]["warna"],
                    lw=1.6, alpha=0.3 if redup else 1.0, zorder=1, solid_capstyle="round")

    transit = _stasiun_transit(jar)
    ax.scatter([jar.koordinat[s][1] for s in jar.koordinat],
               [jar.koordinat[s][0] for s in jar.koordinat],
               s=10, color="#555", alpha=0.5 if redup else 0.9, zorder=2)

    label = set() if redup else set(transit)
    if rute:
        for a, b in zip(rute.simpul, rute.simpul[1:]):
            (la1, lo1), (la2, lo2) = jar.koordinat[a[0]], jar.koordinat[b[0]]
            if a[1] == b[1]:
                ax.plot([lo1, lo2], [la1, la2], color="black", lw=7, zorder=3, solid_capstyle="round")
                ax.plot([lo1, lo2], [la1, la2], color=jar.garis[a[1]]["warna"], lw=4,
                        zorder=4, solid_capstyle="round")
            else:
                ax.plot([lo1, lo2], [la1, la2], color="black", lw=2, ls="--", zorder=4)
        for n in rute.simpul:
            label.add(n[0])
        for s in (rute.asal, rute.tujuan):
            la, lo = jar.koordinat[s]
            ax.scatter([lo], [la], s=140, color="gold", edgecolor="black", zorder=6)

    for s in label:
        la, lo = jar.koordinat[s]
        ax.annotate(s, (lo, la), xytext=(4, 4), textcoords="offset points", fontsize=7, zorder=7)

    _atur_sumbu(jar, ax)
    judul = "Jaringan KRL Jabodetabek + MRT Jakarta"
    if rute:
        judul += f"\n{rute.asal} -> {rute.tujuan}: {rute.menit} menit, {rute.transit} transit"
    ax.set_title(judul)
    ax.legend(handles=[Line2D([0], [0], color=g["warna"], lw=3, label=g["nama"])
                       for g in jar.garis.values()], loc="lower left", fontsize=8)
    ax.text(0.99, 0.01, "Koordinat perkiraan, hanya untuk visualisasi", transform=ax.transAxes,
            ha="right", va="bottom", fontsize=7, color="#777")
    fig.tight_layout()
    return fig


def peta_interaktif(jar: Jaringan, rute: Rute | None = None, file: str = "peta_rute.html") -> str:
    """Peta interaktif di atas peta dunia (butuh paket folium)."""
    import folium

    m = folium.Map(location=[-6.3, 106.85], zoom_start=10, tiles="OpenStreetMap")
    for u, daftar in jar.adj.items():
        for v, _, jenis in daftar:
            if jenis != "naik" or u >= v:
                continue
            folium.PolyLine([jar.koordinat[u[0]], jar.koordinat[v[0]]],
                            color=jar.garis[u[1]]["warna"], weight=3,
                            opacity=0.35 if rute else 0.9).add_to(m)
    for s, (la, lo) in jar.koordinat.items():
        folium.CircleMarker([la, lo], radius=3, color="#333", fill=True, tooltip=s).add_to(m)
    if rute:
        for a, b in zip(rute.simpul, rute.simpul[1:]):
            folium.PolyLine([jar.koordinat[a[0]], jar.koordinat[b[0]]],
                            color="black" if a[1] != b[1] else jar.garis[a[1]]["warna"],
                            weight=7, dash_array="6" if a[1] != b[1] else None).add_to(m)
        for s in (rute.asal, rute.tujuan):
            folium.Marker(jar.koordinat[s], tooltip=s).add_to(m)
    m.save(file)
    return file
