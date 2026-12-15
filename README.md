# Pencari Rute Tercepat KRL dan MRT Jakarta

Proyek Matematika Diskrit (materi **Teori Graf**). Program ini mencari rute terbaik antar stasiun
KRL Commuter Line Jabodetabek (Bogor, Cikarang Loop, Rangkasbitung, Tangerang, Tanjung Priok)
dan MRT Jakarta Utara-Selatan, memakai **graf berbobot** dan **algoritma Dijkstra**.

Dibuat oleh: [Nama Mahasiswa] · [NIM] · [Program Studi, Kampus]

![Contoh peta rute](peta_contoh.png)

## Latar belakang

Naik KRL dan MRT sering berarti harus ganti jalur, dan ganti jalur butuh waktu. Rute dengan
perhentian paling sedikit belum tentu yang tercepat. Agar komputer bisa menjawab "lewat mana yang
paling baik?", peta jaringan diubah menjadi titik dan garis (graf).

## Tujuan

1. Mengubah peta KRL dan MRT menjadi graf berbobot.
2. Membuat program yang mencari rute terpendek dengan algoritma Dijkstra.
3. Membandingkan tiga pilihan rute: tercepat, paling sedikit ganti jalur, paling sedikit berhenti.

## Cara menjalankan

Butuh Python 3.9 atau lebih baru.

```bash
pip install -r requirements.txt
streamlit run app.py
```

Browser akan terbuka. Pilih stasiun asal, stasiun tujuan, dan jenis rute. Ada empat tab:

| Tab | Isi |
|---|---|
| Rute | rute lengkap, total menit, jumlah ganti jalur, dan peta |
| Langkah Dijkstra | geser slider untuk melihat algoritma bekerja satu putaran demi satu putaran |
| Bandingkan mode | tiga jenis rute berdampingan |
| Tentang graf | ukuran graf dan daftar jalur |

Versi terminal (opsional):

```bash
python rute.py "Bogor" "Bundaran HI"                  # rute tercepat
python rute.py "Tangerang" "Cikarang" --semua-mode    # bandingkan 3 mode
python rute.py "Nambo" "Blok M" --peta rute.png       # simpan gambar peta
python rute.py --daftar                               # daftar stasiun
python -m unittest -v                                 # jalankan uji otomatis
```

## Cara kerja program

### Langkah 1. Ubah peta menjadi titik dan garis

Graf dinyatakan sebagai **G = (V, E, w)**.

- **V (titik)**: pasangan *(stasiun, jalur)*. Stasiun tempat ganti jalur dipecah menjadi satu titik
  per jalur, misalnya `Manggarai-B` dan `Manggarai-C`. Dengan begitu waktu pindah jalur bisa
  dihitung sebagai sebuah garis. Jumlah: |V| = 100.
- **E (garis)**: garis *naik* (dua stasiun bersebelahan di satu jalur, 95 buah) dan garis *ganti*
  (pindah jalur atau jalan kaki, 6 buah). |E| = 101.
- **w (bobot)**: angka yang dibawa setiap garis.

Contoh potongan graf (angka = menit):

```
Manggarai-B --6-- Manggarai-C --4-- Sudirman-C --10 (jalan kaki)-- Dukuh Atas-M
```

### Langkah 2. Beri angka pada setiap garis

Setiap garis membawa tiga angka: **w(e) = (t, k, p)**

- `t` = berapa menit,
- `k` = berapa kali ganti jalur,
- `p` = berapa perhentian.

Garis naik bernilai `(menit, 0, 1)`. Garis ganti bernilai `(menit, 1, 0)`.
Biaya satu rute adalah jumlah semua garis yang dilewati: **W(P) = Σ w(e)**.

Tiga jenis rute memakai algoritma yang sama. Bedanya hanya angka mana yang dibandingkan lebih dulu
(perbandingan leksikografis: bila angka pertama sama, baru lihat angka kedua, dan seterusnya):

| Jenis rute | Urutan prioritas |
|---|---|
| Tercepat | (t, k, p) |
| Sedikit ganti jalur | (k, t, p) |
| Sedikit perhentian | (p, t, k) |

### Langkah 3. Jalankan algoritma Dijkstra

Idenya seperti riak air: dari stasiun asal, selalu pilih titik yang **paling dekat** lebih dulu.

1. Jarak stasiun asal = 0. Jarak semua titik lain = ∞ (belum diketahui).
2. Pilih titik `u` dengan jarak terkecil yang belum final (dibantu antrean prioritas / heap).
3. Periksa tiap tetangga `v` dari `u`: apakah lewat `u` lebih dekat? Jika ya, perbarui dengan rumus
   di bawah.
4. Tandai `u` final. Ulangi sampai stasiun tujuan terpilih.

Rumus pembaruan (relaksasi):

```
d[v] ← min( d[v], d[u] + w(u,v) )
π[v] ← u        jika d[v] menjadi lebih kecil
```

Artinya: jarak baru ke `v` = jarak ke `u` + angka garis `u → v`. Nilai baru dipakai hanya bila
lebih kecil dari jarak lama. `π[v]` mencatat "`v` didatangi dari `u`".

Potongan kode intinya (`jaringan.py`, fungsi `cari_rute`):

```python
while antrean:
    _, u = heapq.heappop(antrean)          # (2) ambil yang terdekat
    if u in selesai:
        continue
    selesai.add(u)                         # (4) tandai final
    if u in target:
        akhir = u
        break
    du = jarak[u]
    for v, w, _ in self.adj[u]:            # (3) tiap tetangga
        if v in selesai:
            continue
        nw = (du[0] + w[0], du[1] + w[1], du[2] + w[2])
        if v not in jarak or kunci(nw) < kunci(jarak[v]):
            jarak[v] = nw                  # d[v] ← d[u] + w
            induk[v] = u                   # π[v] ← u
            heapq.heappush(antrean, (kunci(nw), v))
```

### Langkah 4. Susun rutenya

Dari tujuan, ikuti catatan `π` mundur sampai asal, lalu balik urutannya. Perhentian berurutan di
jalur yang sama digabung menjadi satu langkah.

Waktu hitung: **O((|V| + |E|) · log|V|)**, jadi tetap cepat walau jaringan besar.
Syarat: tidak ada bobot negatif (program menolak waktu tempuh ≤ 0).

## Contoh hasil

**Manggarai → Dukuh Atas** (mode tercepat, 24 putaran):

| Putaran | Titik dipilih | Menit | Jarak baru yang dicatat |
|---|---|---|---|
| 1 | Manggarai (B) | 0 | Cikini = 3, Tebet = 3 |
| 2 | Manggarai (C) | 0 | Sudirman = 4, Jatinegara = 6 |
| 5 | Sudirman (C) | 4 | Dukuh Atas (M) = 14 (4 + 10 jalan kaki) |
| 24 | Dukuh Atas (M) | 14 | tujuan tercapai: 14 menit |

- **Bogor → Bundaran HI**: 55 + 6 + 4 + 10 + 2 = **77 menit**, 2 kali ganti jalur.
- **Angke → Juanda**: tercepat 25 menit (2 ganti jalur), pilihan sedikit ganti jalur 30 menit (1 ganti).
- Hanya **74 dari 4.465** pasang stasiun (1,7%) yang rutenya berubah bila jenis rute diganti.
- Hasil Dijkstra sama dengan `networkx.shortest_path_length` pada 200 pasang stasiun acak.
  Ada 8 uji otomatis, semuanya lulus (`python -m unittest -v`).

## Kesimpulan

1. Peta KRL dan MRT berhasil diubah menjadi graf: 100 titik dan 101 garis.
2. Satu titik per jalur di tiap stasiun membuat waktu ganti jalur ikut terhitung.
3. Rute tercepat tidak selalu yang paling sedikit ganti jalur. Karena bobotnya berupa vektor,
   satu algoritma cukup untuk ketiga pilihan rute.

## Struktur file

| File | Isi |
|---|---|
| `app.py` | **program utama**: tampilan web Streamlit |
| `jaringan.py` | pemodelan graf dan algoritma Dijkstra |
| `peta.py` | menggambar peta (matplotlib, folium) |
| `rute.py` | versi terminal |
| `test_rute.py` | uji otomatis |
| `lines.csv` | urutan stasiun tiap jalur dan waktu tempuh antar stasiun |
| `transfers.csv` | tempat ganti jalur dan waktu pindahnya |
| `stations.csv` | koordinat stasiun (hanya untuk peta) |

Menambah jalur baru (misalnya LRT) cukup dengan mengisi ketiga file CSV, tanpa mengubah kode.

## Sumber data dan batasan

- **Urutan stasiun** disusun dari artikel publik (Telkomsel, Kumparan, IDN Times, Fortune Indonesia,
  rumah123, Wikipedia). Sumbernya tidak seluruhnya seragam, jadi sebaiknya dicocokkan dengan peta
  resmi KAI Commuter dan MRT Jakarta.
- **Waktu tempuh antar stasiun adalah perkiraan**, bukan dari jadwal resmi. Satu-satunya patokan
  adalah MRT Lebak Bulus - Bundaran HI sekitar 28-30 menit (dimodelkan 29 menit).
- **Waktu ganti jalur adalah perkiraan** (jalan kaki + menunggu, 4-10 menit).
- **Koordinat stasiun adalah perkiraan** dan hanya dipakai untuk menggambar peta, tidak memengaruhi
  hasil rute.
- **Penyederhanaan**: jalur Cikarang Loop dimodelkan dua arah, padahal aslinya searah. Tidak ada
  jadwal keberangkatan, tarif, KRL Merak, KRL Yogyakarta-Solo, LRT, atau TransJakarta.

Hasil program adalah perkiraan, bukan pengganti aplikasi resmi operator.

## Ide pengembangan

- Isi waktu tempuh dari data jadwal resmi atau GTFS.
- Tambah mode "termurah" dengan tarif berbasis jarak.
- Tambah LRT Jabodebek dan lintas Merak.
- Modelkan arah loop dan frekuensi kereta (waktu tunggu per jalur).
