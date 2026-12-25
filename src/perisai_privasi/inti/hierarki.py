"""Hierarki generalisasi untuk kolom kuasi-identifikasi.

Setiap hierarki memetakan nilai asli (tingkat 0) ke label yang makin umum
sampai tingkat puncak, yang selalu berupa ``*`` (nilai disembunyikan seluruhnya).
Hierarki harus berbentuk pohon: label pada tingkat ``h + 1`` sepenuhnya
ditentukan oleh label pada tingkat ``h``. Sifat ini membuat kelas kesetaraan
hanya dapat menyatu, tidak pernah terpecah, ketika generalisasi dinaikkan,
sehingga pencarian kisi generalisasi menjadi monoton (Samarati, 2001).

Seluruh hierarki dinyatakan sebagai ekspresi Polars agar generalisasi satu
kolom untuk semua rekaman dihitung dalam satu operasi vektor.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, override

import polars as pl

from perisai_privasi.inti.galat import GalatData

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

PUNCAK = "*"
"""Label tingkat puncak: nilai disembunyikan seluruhnya."""

KOSONG = "(kosong)"
"""Label untuk sel kosong di bawah tingkat puncak."""


class Hierarki(ABC):
    """Kontrak hierarki generalisasi satu kolom."""

    jenis: str

    @property
    @abstractmethod
    def tinggi(self) -> int:
        """Jumlah tingkat di atas nilai asli; tingkat ``tinggi`` selalu ``*``."""

    @abstractmethod
    def _label(self, kolom: pl.Expr, tingkat: int) -> pl.Expr:
        """Label untuk ``1 <= tingkat < tinggi`` dari kolom yang sudah sah."""

    @abstractmethod
    def masalah(self, seri: pl.Series) -> list[str]:
        """Daftar nilai yang tidak dapat diproses hierarki ini, paling banyak tiga."""

    def uraian(self, tingkat: int) -> str:
        """Nama singkat tingkat generalisasi untuk laporan, tanpa contoh nilai data."""
        if not 0 <= tingkat <= self.tinggi:
            msg = f"tingkat {tingkat} di luar rentang 0..{self.tinggi}"
            raise ValueError(msg)
        if tingkat == 0:
            return "nilai asli"
        if tingkat == self.tinggi:
            return "disembunyikan"
        return self._uraian(tingkat)

    def _uraian(self, tingkat: int) -> str:
        """Nama tingkat antara ``1 <= tingkat < tinggi``."""
        return f"tingkat {tingkat}"

    def ekspresi(self, kolom: str, tingkat: int) -> pl.Expr:
        """Ekspresi Polars yang menghasilkan label generalisasi bertipe teks."""
        if not 0 <= tingkat <= self.tinggi:
            msg = f"tingkat {tingkat} di luar rentang 0..{self.tinggi}"
            raise ValueError(msg)
        if tingkat == self.tinggi:
            return pl.lit(PUNCAK, dtype=pl.String)
        asli = pl.col(kolom).cast(pl.String)
        if tingkat == 0:
            return asli.fill_null(KOSONG)
        return (
            pl.when(asli.is_null())
            .then(pl.lit(KOSONG))
            .otherwise(self._label(asli, tingkat))
            .cast(pl.String)
        )

    def validasi(self, nama: str, seri: pl.Series) -> None:
        """Lempar :class:`GalatData` bila ada nilai yang tidak dapat digeneralisasi."""
        salah = self.masalah(seri)
        if salah:
            contoh = ", ".join(repr(s) for s in salah)
            msg = f"kolom '{nama}' berisi nilai yang tidak sesuai hierarki {self.jenis}: {contoh}"
            raise GalatData(msg)


def _contoh_salah(seri: pl.Series, sah: pl.Series) -> list[str]:
    salah = seri.filter(seri.is_not_null() & ~sah.fill_null(value=False))
    return [str(v) for v in salah.unique(maintain_order=True).head(3).to_list()]


@dataclass(frozen=True, slots=True)
class HierarkiTekan(Hierarki):
    """Hierarki dua tingkat: nilai asli atau ``*``."""

    jenis: str = "tekan"

    @property
    @override
    def tinggi(self) -> int:
        return 1

    @override
    def _label(
        self, kolom: pl.Expr, tingkat: int
    ) -> pl.Expr:  # pragma: no cover - tidak terjangkau
        raise AssertionError

    @override
    def masalah(self, seri: pl.Series) -> list[str]:
        return []


@dataclass(frozen=True, slots=True)
class HierarkiInterval(Hierarki):
    """Bilangan bulat yang dikelompokkan ke interval bersarang.

    ``lebar`` naik dan setiap lebar habis dibagi lebar sebelumnya, misalnya
    ``(5, 10, 20)``. Interval berjangkar pada ``minimum``: dengan lebar 5 dan
    minimum 0, nilai 37 menjadi ``35-39``.
    """

    lebar: tuple[int, ...]
    minimum: int = 0
    jenis: str = "interval"

    @property
    @override
    def tinggi(self) -> int:
        return len(self.lebar) + 1

    @override
    def _uraian(self, tingkat: int) -> str:
        return f"interval selebar {self.lebar[tingkat - 1]}"

    @override
    def _label(self, kolom: pl.Expr, tingkat: int) -> pl.Expr:
        w = self.lebar[tingkat - 1]
        angka = kolom.str.strip_chars().cast(pl.Int64)
        bawah = ((angka - self.minimum) // w) * w + self.minimum
        return pl.format("{}-{}", bawah, bawah + (w - 1))

    @override
    def masalah(self, seri: pl.Series) -> list[str]:
        teks = seri.cast(pl.String).str.strip_chars()
        angka = teks.cast(pl.Int64, strict=False)
        sah = angka.is_not_null() & (angka >= self.minimum)
        return _contoh_salah(seri.cast(pl.String), sah)


@dataclass(frozen=True, slots=True)
class HierarkiTanggal(Hierarki):
    """Tanggal ISO ``YYYY-MM-DD`` → bulan → tahun → dasawarsa → ``*``."""

    jenis: str = "tanggal"

    @property
    @override
    def tinggi(self) -> int:
        return 4

    @override
    def _uraian(self, tingkat: int) -> str:
        return ("bulan dan tahun", "tahun", "dasawarsa")[tingkat - 1]

    @override
    def _label(self, kolom: pl.Expr, tingkat: int) -> pl.Expr:
        teks = kolom.str.strip_chars()
        if tingkat == 1:
            return teks.str.slice(0, 7)
        if tingkat == 2:
            return teks.str.slice(0, 4)
        awal = teks.str.slice(0, 3)
        return pl.format("{}0-{}9", awal, awal)

    @override
    def masalah(self, seri: pl.Series) -> list[str]:
        teks = seri.cast(pl.String).str.strip_chars()
        sah = (
            teks.str.contains(r"^\d{4}-\d{2}-\d{2}$")
            & teks.str.to_date("%Y-%m-%d", strict=False).is_not_null()
        )
        return _contoh_salah(seri.cast(pl.String), sah)


@dataclass(frozen=True, slots=True)
class HierarkiSegmen(Hierarki):
    """Kode bertingkat yang dipotong per segmen, misalnya kode wilayah.

    Dengan ``pemisah='.'`` dan ``simpan=(3, 2, 1)``, kode desa ``99.01.03.2004``
    menjadi ``99.01.03`` (kecamatan), ``99.01`` (kabupaten), ``99`` (provinsi),
    lalu ``*``. Semua nilai harus memiliki lebih banyak segmen daripada
    ``simpan[0]``.
    """

    simpan: tuple[int, ...]
    pemisah: str = "."
    jenis: str = "segmen"

    @property
    @override
    def tinggi(self) -> int:
        return len(self.simpan) + 1

    @override
    def _uraian(self, tingkat: int) -> str:
        return f"{self.simpan[tingkat - 1]} segmen awal"

    @override
    def _label(self, kolom: pl.Expr, tingkat: int) -> pl.Expr:
        n = self.simpan[tingkat - 1]
        return (
            kolom.str.strip_chars().str.split(self.pemisah).list.slice(0, n).list.join(self.pemisah)
        )

    @override
    def masalah(self, seri: pl.Series) -> list[str]:
        teks = seri.cast(pl.String).str.strip_chars()
        segmen = teks.str.split(self.pemisah)
        cukup = segmen.list.len() > self.simpan[0]
        tanpa_kosong = ~segmen.list.eval(pl.element().str.len_chars() == 0).list.any()
        return _contoh_salah(seri.cast(pl.String), cukup & tanpa_kosong)


@dataclass(frozen=True, slots=True)
class HierarkiKategori(Hierarki):
    """Kategori yang dipetakan ke induknya tingkat demi tingkat.

    ``tingkat[0]`` memetakan nilai asli ke kelompok tingkat 1, ``tingkat[1]``
    memetakan kelompok tingkat 1 ke kelompok tingkat 2, dan seterusnya.
    """

    tingkat: tuple[Mapping[str, str], ...]
    jenis: str = "kategori"

    @property
    @override
    def tinggi(self) -> int:
        return len(self.tingkat) + 1

    @override
    def _uraian(self, tingkat: int) -> str:
        return f"kelompok tingkat {tingkat}"

    @override
    def _label(self, kolom: pl.Expr, tingkat: int) -> pl.Expr:
        hasil = kolom.str.strip_chars()
        for peta in self.tingkat[:tingkat]:
            hasil = hasil.replace_strict(dict(peta), return_dtype=pl.String)
        return hasil

    @override
    def masalah(self, seri: pl.Series) -> list[str]:
        teks = seri.cast(pl.String).str.strip_chars()
        sah = teks.is_in(list(self.tingkat[0]))
        return _contoh_salah(seri.cast(pl.String), sah)


def nilai_hierarki(hierarki: Hierarki, nilai: Sequence[str], tingkat: int) -> list[str]:
    """Generalisasi daftar nilai; dipakai untuk penjelasan dan pengujian."""
    seri = pl.Series("x", list(nilai), dtype=pl.String)
    hierarki.validasi("x", seri)
    hasil = pl.DataFrame({"x": seri}).with_columns(hierarki.ekspresi("x", tingkat).alias("x"))
    return [str(v) for v in hasil["x"].to_list()]
