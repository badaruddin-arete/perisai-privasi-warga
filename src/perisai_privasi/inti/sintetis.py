"""Pembangkit data warga sintetis untuk contoh, pengujian, dan situs.

Seluruh nilai rekaan. Kode wilayah memakai kode provinsi rekaan ``99`` dengan
kabupaten dan desa yang dikarang, NIK sintetis mengikuti struktur 16 digit
dengan awalan wilayah rekaan itu, dan nomor telepon memakai awalan ``0800``.
Peluang kondisi kesehatan dan program bantuan dipilih untuk
menghasilkan kelas kecil dan kelas homogen yang memperlihatkan kerja
k-anonymity dan l-diversity; peluang itu bukan statistik penduduk.
"""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING

import polars as pl

if TYPE_CHECKING:
    import random

DESA: tuple[tuple[str, str, int], ...] = (
    ("99.01.01.2001", "Sukamaju", 26),
    ("99.01.01.2002", "Mekarsari", 18),
    ("99.01.01.2003", "Tanjung Harapan", 9),
    ("99.01.02.2001", "Sidomulyo", 22),
    ("99.01.02.2002", "Karang Anyar", 7),
    ("99.01.03.2001", "Bukit Indah", 10),
    ("99.01.03.2002", "Pasir Putih", 5),
    ("99.01.03.2003", "Lubuk Raya", 3),
)
"""Kode desa rekaan, nama, dan bobot jumlah penduduk."""

PEKERJAAN: tuple[tuple[str, int], ...] = (
    ("Petani", 20),
    ("Buruh tani", 12),
    ("Nelayan", 5),
    ("Pedagang", 10),
    ("Buruh harian lepas", 12),
    ("Pengemudi ojek", 5),
    ("Guru honorer", 3),
    ("Mengurus rumah tangga", 16),
    ("Pelajar atau mahasiswa", 6),
    ("Pensiunan", 3),
    ("Belum bekerja", 8),
)

KONDISI: tuple[str, ...] = (
    "Tidak ada penyakit kronis",
    "Hipertensi",
    "Diabetes melitus",
    "Penyakit jantung",
    "Tuberkulosis",
    "Disabilitas fisik",
    "Disabilitas sensorik",
    "Gangguan jiwa",
)

BANTUAN: tuple[tuple[str, int], ...] = (
    ("Bantuan pangan", 34),
    ("Bantuan tunai bersyarat", 22),
    ("BLT Dana Desa", 18),
    ("Belum menerima", 26),
)

_DEPAN_L = (
    "Ahmad",
    "Budi",
    "Dedi",
    "Eko",
    "Fajar",
    "Hendra",
    "Irfan",
    "Joko",
    "Rahmat",
    "Slamet",
    "Taufik",
    "Yusuf",
)
_DEPAN_P = (
    "Ani",
    "Dewi",
    "Fitri",
    "Indah",
    "Lestari",
    "Nur",
    "Rina",
    "Sari",
    "Siti",
    "Tuti",
    "Wati",
    "Yuni",
)
_BELAKANG = (
    "Pratama",
    "Saputra",
    "Wijaya",
    "Hidayat",
    "Lubis",
    "Siregar",
    "Nasution",
    "Harahap",
    "Rahayu",
    "Kusuma",
    "Santoso",
    "Putri",
)
_DUSUN = ("Mawar", "Melati", "Kenanga", "Cempaka", "Anggrek", "Teratai")

_AWAL = dt.date(1940, 1, 1)
_AKHIR = dt.date(2007, 12, 31)


def _pilih_berbobot[T](pilihan: tuple[tuple[T, int], ...], acak: random.Random) -> T:
    nilai = [p for p, _ in pilihan]
    bobot = [b for _, b in pilihan]
    return acak.choices(nilai, weights=bobot, k=1)[0]


def _kondisi(umur: int, acak: random.Random) -> str:
    # Bobot naik bersama umur untuk penyakit kronis; angka rekaan untuk demonstrasi.
    tua = umur >= 55
    bobot = (
        52 if not tua else 30,
        8 if not tua else 26,
        4 if not tua else 14,
        2 if not tua else 9,
        3,
        4 if not tua else 7,
        3 if not tua else 6,
        2,
    )
    return acak.choices(KONDISI, weights=bobot, k=1)[0]


def buat_warga(jumlah: int, acak: random.Random) -> pl.DataFrame:
    """Bangkitkan ``jumlah`` rekaman warga rekaan."""
    if jumlah < 1:
        msg = "jumlah rekaman harus positif"
        raise ValueError(msg)
    rentang = (_AKHIR - _AWAL).days
    kolom: dict[str, list[str]] = {
        k: []
        for k in (
            "nik",
            "nama",
            "nomor_hp",
            "alamat",
            "tanggal_lahir",
            "jenis_kelamin",
            "kode_wilayah",
            "pekerjaan",
            "jumlah_anggota_keluarga",
            "kondisi_kesehatan",
            "jenis_bantuan",
        )
    }
    desa = tuple((kode, bobot) for kode, _, bobot in DESA)
    for urut in range(jumlah):
        kode = _pilih_berbobot(desa, acak)
        lahir = _AWAL + dt.timedelta(days=acak.randrange(rentang + 1))
        kelamin = acak.choice(("L", "P"))
        umur = 2026 - lahir.year
        hari = lahir.day + (40 if kelamin == "P" else 0)
        kec = kode.split(".")[2]
        nik = f"9901{kec}{hari:02d}{lahir.month:02d}{lahir.year % 100:02d}{urut % 10_000:04d}"
        depan = acak.choice(_DEPAN_L if kelamin == "L" else _DEPAN_P)
        pekerjaan = _pilih_berbobot(PEKERJAAN, acak)
        if umur >= 60 and acak.random() < 0.4:
            pekerjaan = "Pensiunan"
        if umur <= 22 and acak.random() < 0.6:
            pekerjaan = "Pelajar atau mahasiswa"
        kolom["nik"].append(nik)
        kolom["nama"].append(f"{depan} {acak.choice(_BELAKANG)}")
        kolom["nomor_hp"].append(f"0800{acak.randrange(10**8):08d}")
        kolom["alamat"].append(
            f"Dusun {acak.choice(_DUSUN)} RT {acak.randint(1, 9):02d} RW {acak.randint(1, 5):02d}"
        )
        kolom["tanggal_lahir"].append(lahir.isoformat())
        kolom["jenis_kelamin"].append(kelamin)
        kolom["kode_wilayah"].append(kode)
        kolom["pekerjaan"].append(pekerjaan)
        kolom["jumlah_anggota_keluarga"].append(str(min(9, max(1, round(acak.gauss(4, 1.6))))))
        kolom["kondisi_kesehatan"].append(_kondisi(umur, acak))
        kolom["jenis_bantuan"].append(_pilih_berbobot(BANTUAN, acak))
    return pl.DataFrame(kolom, schema=dict.fromkeys(kolom, pl.String))
