"""Antarmuka web (Streamlit) untuk pencari rute KRL + MRT Jakarta.

Jalankan:
    pip install -r requirements.txt
    streamlit run app.py
"""
import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from jaringan import URUTAN_MODE, Jaringan
from peta import buat_figur, gambar_langkah

NAMA_MODE = {
    "tercepat": "Tercepat (menit paling sedikit)",
    "sedikit_transit": "Paling sedikit transit",
    "sedikit_perhentian": "Paling sedikit perhentian",
}

st.set_page_config(page_title="Rute KRL & MRT Jakarta", layout="wide")


@st.cache_resource
def muat_jaringan() -> Jaringan:
    return Jaringan()


jar = muat_jaringan()
stasiun = jar.daftar_stasiun()

st.title("Pencari Rute KRL + MRT Jakarta")
st.caption("Rute terpendek pada graf berbobot dengan algoritma Dijkstra "
           "(Teori Graf, Matematika Diskrit)")

with st.sidebar:
    st.header("Perjalanan")
    asal = st.selectbox("Stasiun asal", stasiun, index=stasiun.index("Bogor"))
    tujuan = st.selectbox("Stasiun tujuan", stasiun, index=stasiun.index("Bundaran HI"))
    mode = st.radio("Prioritas rute", list(URUTAN_MODE), format_func=NAMA_MODE.get)
    st.info("Waktu tempuh, waktu transit, dan koordinat adalah perkiraan, "
            "bukan data resmi operator.")

if asal == tujuan:
    st.warning("Pilih stasiun asal dan tujuan yang berbeda.")
    st.stop()

jejak: list = []
rute = jar.cari_rute(asal, tujuan, mode, jejak=jejak)

tab_rute, tab_dijkstra, tab_banding, tab_graf = st.tabs(
    ["Rute", "Langkah Dijkstra", "Bandingkan mode", "Tentang graf"])

# ------------------------------------------------------------------ tab 1
with tab_rute:
    m1, m2, m3 = st.columns(3)
    m1.metric("Perkiraan waktu", f"{rute.menit} menit")
    m2.metric("Transit", rute.transit)
    m3.metric("Perhentian", rute.perhentian)

    kiri, kanan = st.columns([2, 3])
    with kiri:
        st.subheader("Petunjuk")
        for i, lg in enumerate(rute.langkah, 1):
            info = jar.garis[lg.garis]
            if lg.jenis == "naik":
                hop = len(lg.stasiun) - 1
                st.markdown(f"**{i}. Naik {info['nama']}**  \n"
                            f"{lg.stasiun[0]} → {lg.stasiun[-1]} "
                            f"({hop} perhentian, {lg.menit} menit)")
                if hop > 1:
                    with st.expander("Stasiun yang dilewati"):
                        st.write(", ".join(lg.stasiun[1:-1]))
            elif lg.stasiun[0] == lg.stasiun[1]:
                st.markdown(f"**{i}. Pindah ke {info['nama']}** di {lg.stasiun[0]} "
                            f"(~{lg.menit} menit)")
            else:
                st.markdown(f"**{i}. Jalan kaki** {lg.stasiun[0]} → {lg.stasiun[1]}, "
                            f"lanjut {info['nama']} (~{lg.menit} menit)")
    with kanan:
        fig = buat_figur(jar, rute, ukuran=(11, 8))
        st.pyplot(fig)
        plt.close(fig)

# ------------------------------------------------------------------ tab 2
with tab_dijkstra:
    st.write("Geser slider untuk melihat satu iterasi Dijkstra: simpul dengan jarak "
             "sementara terkecil diambil, lalu jarak tetangganya diperbarui.")
    n = len(jejak)
    langkah_ke = st.slider("Langkah ke-", 1, n, 1) if n > 1 else 1
    foto = jejak[langkah_ke - 1]
    terakhir = langkah_ke == n

    kiri, kanan = st.columns([3, 2])
    with kiri:
        fig = gambar_langkah(jar, foto, rute if terakhir else None)
        st.pyplot(fig)
        plt.close(fig)
        st.caption("Oranye: sedang diproses | Hijau: jarak sudah final | "
                   "Biru: jarak baru diperbarui | Merah: rute terpendek")
    with kanan:
        st.subheader(f"Langkah {langkah_ke}: proses {foto['sekarang'][0]} "
                     f"({jar.garis[foto['sekarang'][1]]['nama']})")
        if foto["diperbarui"]:
            st.write("Jarak diperbarui untuk: " + ", ".join(
                f"{s} ({g})" for s, g in foto["diperbarui"]))
        else:
            st.write("Tidak ada jarak yang diperbarui.")
        tabel = pd.DataFrame(
            [{"Stasiun": s, "Garis": g, "Jarak (menit)": d,
              "Final": "✓" if (s, g) in foto["selesai"] else ""}
             for (s, g), d in sorted(foto["jarak"].items(), key=lambda t: t[1])])
        st.dataframe(tabel, hide_index=True)
        if terakhir:
            st.success(f"Rute terbaik: {rute.asal} → {rute.tujuan}, {rute.menit} menit")

# ------------------------------------------------------------------ tab 3
with tab_banding:
    st.write("Graf yang sama, hanya urutan prioritas bobotnya yang berbeda.")
    baris = []
    for md in URUTAN_MODE:
        r = jar.cari_rute(asal, tujuan, md)
        baris.append({"Mode": NAMA_MODE[md], "Menit": r.menit,
                      "Transit": r.transit, "Perhentian": r.perhentian,
                      "Garis yang dipakai": " → ".join(
                          jar.garis[lg.garis]["nama"] for lg in r.langkah if lg.jenis == "naik")})
    st.dataframe(pd.DataFrame(baris), hide_index=True)

# ------------------------------------------------------------------ tab 4
with tab_graf:
    info = jar.info()
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Stasiun", info["stasiun"])
    c2.metric("Simpul (stasiun, garis)", info["simpul"])
    c3.metric("Sisi naik", info["sisi_naik"])
    c4.metric("Sisi transit", info["sisi_transit"])
    st.markdown("""
**Pemodelan.** G = (V, E, w). Simpul V adalah pasangan *(stasiun, garis)*, sehingga stasiun
transit seperti Manggarai punya dua simpul yang dihubungkan sisi transit berbobot waktu pindah.
Bobot w berupa vektor *(menit, transit, perhentian)*, dan mode rute hanya mengubah urutan prioritas
komponennya. Kompleksitas Dijkstra dengan heap: O((V + E) log V).

**Batasan data.** Urutan stasiun disusun dari sumber publik. Waktu tempuh, waktu transit, dan
koordinat adalah perkiraan. Jalur Cikarang Loop dimodelkan dua arah (aslinya searah).
""")
    fig = buat_figur(jar, None, ukuran=(11, 7))
    st.pyplot(fig)
    plt.close(fig)
