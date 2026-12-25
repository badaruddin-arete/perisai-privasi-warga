"""Anonimisasi dengan pencarian kisi generalisasi domain penuh.

Setiap simpul kisi adalah satu kombinasi tingkat generalisasi untuk semua kolom
kuasi, misalnya ``(2, 0, 1)``: tanggal lahir menjadi tahun, jenis kelamin
apa adanya, kode wilayah menjadi kecamatan. Pada satu simpul, rekaman di kelas
yang lebih kecil dari ``k`` atau yang memiliki kurang dari ``l`` nilai sensitif
berbeda disupresi (dibuang). Simpul layak bila rekaman yang disupresi tidak
melebihi batas kebijakan (Samarati, 2001; Sweeney, 2002).

Kelayakan bersifat monoton: menaikkan satu tingkat hanya menyatukan kelas,
sehingga rekaman yang disupresi pada simpul atas selalu merupakan himpunan
bagian dari rekaman yang disupresi pada simpul bawahnya. Kisi dievaluasi
seluruhnya; untuk tabel desa dengan lima kuasi-identifikasi jumlahnya ratusan
simpul, sehingga simpul optimum dijamin ditemukan, bukan diperkirakan.

Simpul terpilih adalah simpul layak dengan kehilangan informasi terkecil.
Kehilangan informasi satu rekaman adalah rata-rata berbobot ``h_i / H_i`` atas
kolom kuasi (kebalikan ukuran presisi Sweeney, dengan bobot kepentingan dari
kebijakan); rekaman yang disupresi dihitung kehilangan penuh. Seri dipecahkan
dengan metrik daya beda (*discernibility*), lalu jumlah tingkat, lalu urutan
leksikografis.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from fractions import Fraction
from typing import TYPE_CHECKING

import polars as pl

from perisai_privasi.inti.galat import GalatData
from perisai_privasi.inti.kebijakan import Peran
from perisai_privasi.inti.risiko import Risiko, ukur

if TYPE_CHECKING:
    from collections.abc import Sequence

    from perisai_privasi.inti.kebijakan import Kebijakan

SIMPUL_MAKS = 50_000
"""Batas jumlah simpul kisi yang dievaluasi."""


@dataclass(frozen=True, slots=True)
class EvaluasiSimpul:
    """Hasil evaluasi satu simpul kisi."""

    tingkat: tuple[int, ...]
    layak: bool
    tersupresi: int
    jumlah_kelas: int
    kehilangan: Fraction
    daya_beda: int

    @property
    def tinggi(self) -> int:
        """Jumlah tingkat generalisasi pada simpul ini."""
        return sum(self.tingkat)


@dataclass(frozen=True, slots=True)
class HasilAnonimisasi:
    """Data rilis beserta jejak keputusan anonimisasi."""

    rilis: pl.DataFrame
    kuasi: tuple[str, ...]
    tinggi_hierarki: tuple[int, ...]
    terpilih: EvaluasiSimpul
    simpul: tuple[EvaluasiSimpul, ...]
    risiko_awal: Risiko
    risiko_akhir: Risiko
    kolom_dibuang: tuple[str, ...]


def _nama_label(kolom: str, tingkat: int) -> str:
    return f"\x00{kolom}\x00{tingkat}"


def siapkan_label(data: pl.DataFrame, kebijakan: Kebijakan) -> pl.DataFrame:
    """Hitung label setiap kolom kuasi untuk setiap tingkat sekaligus."""
    ekspresi: list[pl.Expr] = []
    for kolom in kebijakan.kuasi:
        hierarki = kebijakan.hierarki(kolom)
        hierarki.validasi(kolom, data.get_column(kolom))
        ekspresi.extend(
            hierarki.ekspresi(kolom, h).alias(_nama_label(kolom, h))
            for h in range(hierarki.tinggi + 1)
        )
    sensitif = [
        pl.col(s).cast(pl.String).fill_null("\x00").alias(_nama_label(s, -1))
        for s in kebijakan.sensitif
    ]
    return data.select([*ekspresi, *sensitif])


def evaluasi_simpul(
    label: pl.DataFrame,
    kebijakan: Kebijakan,
    tingkat: Sequence[int],
) -> EvaluasiSimpul:
    """Evaluasi satu simpul pada tabel label dari :func:`siapkan_label`."""
    kuasi = kebijakan.kuasi
    tinggi = [kebijakan.hierarki(q).tinggi for q in kuasi]
    n = label.height
    kunci = [_nama_label(q, h) for q, h in zip(kuasi, tingkat, strict=True)]
    agregasi: list[pl.Expr] = [pl.len().alias("n")]
    l_target = kebijakan.syarat.l
    if l_target is not None:
        agregasi.extend(
            pl.col(_nama_label(s, -1)).n_unique().alias(f"l{i}")
            for i, s in enumerate(kebijakan.sensitif)
        )
    kelas = label.group_by(kunci).agg(agregasi)
    gagal = pl.col("n") < kebijakan.syarat.k
    if l_target is not None:
        for i in range(len(kebijakan.sensitif)):
            gagal |= pl.col(f"l{i}") < l_target
    kelas = kelas.with_columns(gagal.alias("gagal"))
    tersupresi = int(kelas.filter(pl.col("gagal")).get_column("n").sum())
    bertahan = kelas.filter(~pl.col("gagal")).get_column("n")
    sisa = n - tersupresi
    batas = kebijakan.syarat.batas_supresi * n
    layak = sisa > 0 and tersupresi <= batas
    bobot = [kebijakan.cari(q).bobot for q in kuasi]
    rata_tingkat = sum(
        (b * Fraction(h, t) for h, t, b in zip(tingkat, tinggi, bobot, strict=True)), Fraction(0)
    ) / sum(bobot, Fraction(0))
    kehilangan = (sisa * rata_tingkat + tersupresi) / n
    daya_beda = int((bertahan * bertahan).sum()) + tersupresi * n
    return EvaluasiSimpul(
        tingkat=tuple(tingkat),
        layak=layak,
        tersupresi=tersupresi,
        jumlah_kelas=bertahan.len(),
        kehilangan=kehilangan,
        daya_beda=daya_beda,
    )


def _kunci_urut(e: EvaluasiSimpul) -> tuple[Fraction, int, int, tuple[int, ...]]:
    return (e.kehilangan, e.daya_beda, e.tinggi, e.tingkat)


def semua_simpul(tinggi: Sequence[int]) -> list[tuple[int, ...]]:
    """Seluruh simpul kisi, diurutkan menurut jumlah tingkat lalu leksikografis."""
    simpul = list(itertools.product(*(range(t + 1) for t in tinggi)))
    simpul.sort(key=lambda s: (sum(s), s))
    return simpul


def generalisasi(data: pl.DataFrame, kebijakan: Kebijakan, tingkat: Sequence[int]) -> pl.DataFrame:
    """Ganti kolom kuasi dengan label pada ``tingkat``; kolom lain tidak diubah."""
    return data.with_columns(
        kebijakan.hierarki(q).ekspresi(q, h).alias(q)
        for q, h in zip(kebijakan.kuasi, tingkat, strict=True)
    )


def anonimkan(data: pl.DataFrame, kebijakan: Kebijakan) -> HasilAnonimisasi:
    """Cari simpul optimum, terapkan, lalu kembalikan data rilis dan jejaknya.

    Data rilis tidak memuat kolom identitas, tidak memuat rekaman yang
    disupresi, dan diurutkan menurut seluruh kolomnya sehingga urutan baris
    asli (yang sering mengikuti urutan pendaftaran atau NIK) tidak ikut terbawa.
    """
    if data.height == 0:
        msg = "data kosong; tidak ada yang dapat dirilis"
        raise GalatData(msg)
    kuasi = kebijakan.kuasi
    tinggi = tuple(kebijakan.hierarki(q).tinggi for q in kuasi)
    calon = semua_simpul(tinggi)
    if len(calon) > SIMPUL_MAKS:
        msg = (
            f"kisi generalisasi berisi {len(calon)} simpul (batas {SIMPUL_MAKS}); "
            "kurangi jumlah kolom kuasi atau tingkat hierarkinya"
        )
        raise GalatData(msg)
    label = siapkan_label(data, kebijakan)
    hasil = tuple(evaluasi_simpul(label, kebijakan, s) for s in calon)
    layak = [e for e in hasil if e.layak]
    syarat = kebijakan.syarat
    if not layak:
        l_teks = f" dan l={syarat.l}" if syarat.l is not None else ""
        msg = (
            f"tidak ada generalisasi yang memenuhi k={syarat.k}{l_teks} dengan supresi paling "
            f"banyak {float(syarat.batas_supresi):.0%}; data terlalu sedikit atau nilai sensitif "
            "terlalu seragam untuk dirilis per rekaman"
        )
        raise GalatData(msg)
    terpilih = min(layak, key=_kunci_urut)

    tergeneralisasi = generalisasi(data, kebijakan, terpilih.tingkat)
    kunci = list(kuasi)
    ukuran = pl.len().over(kunci)
    kondisi = ukuran >= syarat.k
    if syarat.l is not None:
        for s in kebijakan.sensitif:
            kondisi &= (
                pl.col(s).cast(pl.String).fill_null("\x00").n_unique().over(kunci) >= syarat.l
            )
    dibuang = kebijakan.identitas
    simpan = [k.nama for k in kebijakan.kolom if k.peran is not Peran.IDENTITAS]
    rilis = (
        tergeneralisasi.filter(kondisi)
        .select(simpan)
        .sort(simpan, nulls_last=True, maintain_order=False)
    )
    return HasilAnonimisasi(
        rilis=rilis,
        kuasi=kuasi,
        tinggi_hierarki=tinggi,
        terpilih=terpilih,
        simpul=hasil,
        risiko_awal=ukur(data, kuasi, kebijakan.sensitif, syarat.k),
        risiko_akhir=ukur(rilis, kuasi, kebijakan.sensitif, syarat.k),
        kolom_dibuang=dibuang,
    )
