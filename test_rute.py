"""Uji otomatis. Jalankan: python -m unittest -v"""
import itertools
import random
import unittest

from jaringan import Jaringan, URUTAN_MODE

try:
    import networkx as nx
except ImportError:  # pragma: no cover
    nx = None


class UjiJaringan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.jar = Jaringan()

    def test_data_konsisten(self):
        # setiap stasiun di lines.csv punya koordinat (sudah divalidasi saat memuat)
        self.assertGreater(len(self.jar.daftar_stasiun()), 90)
        self.assertEqual(set(self.jar.garis), {"B", "C", "R", "T", "P", "M"})

    def test_mrt_satu_garis(self):
        r = self.jar.cari_rute("Lebak Bulus", "Bundaran HI")
        self.assertEqual(r.transit, 0)
        self.assertEqual(r.perhentian, 12)
        self.assertEqual(r.menit, 29)  # sumber: sekitar 28-30 menit

    def test_transit_manggarai(self):
        r = self.jar.cari_rute("Bogor", "Cikarang")
        self.assertEqual(r.transit, 1)
        self.assertTrue(any(l.jenis == "transit" and l.stasiun[0] == "Manggarai" for l in r.langkah))

    def test_krl_ke_mrt_lewat_sudirman_dukuh_atas(self):
        r = self.jar.cari_rute("Bogor", "Bundaran HI")
        transit = [l.stasiun for l in r.langkah if l.jenis == "transit"]
        self.assertIn(["Sudirman", "Dukuh Atas"], transit)

    def test_simetris(self):
        for a, b in [("Bogor", "Tangerang"), ("Nambo", "Tanjung Priok"), ("Rangkasbitung", "Blok M")]:
            self.assertEqual(self.jar.cari_rute(a, b).menit, self.jar.cari_rute(b, a).menit)

    def test_nama_tidak_peka_huruf(self):
        self.assertEqual(self.jar.cocokkan("bundaran hi"), "Bundaran HI")
        with self.assertRaises(KeyError):
            self.jar.cocokkan("Stasiun Antah Berantah")

    def test_sedikit_transit_tidak_lebih_banyak_transit(self):
        random.seed(1)
        stasiun = self.jar.daftar_stasiun()
        for _ in range(150):
            a, b = random.sample(stasiun, 2)
            cepat = self.jar.cari_rute(a, b, "tercepat")
            sedikit = self.jar.cari_rute(a, b, "sedikit_transit")
            self.assertLessEqual(sedikit.transit, cepat.transit)
            self.assertLessEqual(cepat.menit, sedikit.menit)

    @unittest.skipIf(nx is None, "networkx tidak terpasang")
    def test_dijkstra_sama_dengan_networkx(self):
        g = nx.Graph()
        for u, daftar in self.jar.adj.items():
            for v, w, _ in daftar:
                g.add_edge(u, v, weight=w[0])
        random.seed(2)
        stasiun = self.jar.daftar_stasiun()
        for _ in range(200):
            a, b = random.sample(stasiun, 2)
            terbaik = min(
                nx.shortest_path_length(g, s, t, weight="weight")
                for s, t in itertools.product(self.jar.simpul_stasiun[a], self.jar.simpul_stasiun[b])
            )
            self.assertEqual(self.jar.cari_rute(a, b).menit, terbaik, f"{a} -> {b}")


if __name__ == "__main__":
    unittest.main()
