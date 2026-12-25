"""Pemindai pengenal langsung yang terselip di kolom non-identitas.

Kebijakan yang salah menyatakan peran kolom adalah sumber kebocoran paling
sederhana: kolom NIK yang dinyatakan ``lain`` akan dirilis utuh. Pemindai ini
memeriksa isi setiap kolom yang tidak dinyatakan sebagai identitas dan
menolak rilis bila polanya menyerupai NIK, nomor telepon seluler, atau alamat
surel. Pemindai juga mencocokkan kolom data dengan kebijakan: kolom yang tidak
dinyatakan atau dinyatakan tetapi tidak ada sama-sama ditolak.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import TYPE_CHECKING

import polars as pl

from perisai_privasi.inti.galat import GalatData
from perisai_privasi.inti.kebijakan import Peran

if TYPE_CHECKING:
    from perisai_privasi.inti.kebijakan import Kebijakan

AMBANG_POLA = 0.5
"""Proporsi nilai yang cocok dengan pola agar kolom dianggap berisi pengenal langsung."""

AMBANG_UNIK = 0.9
"""Proporsi nilai unik yang membuat kolom ``lain`` patut dicurigai sebagai pengenal."""

REKAMAN_MIN_UNIK = 50
"""Jumlah rekaman minimum sebelum pemeriksaan keunikan dijalankan."""

_POLA: dict[str, tuple[str, bool]] = {
    "NIK": (r"^\d{16}$", True),
    "nomor telepon seluler": (r"^(\+62|62|0)8\d{7,11}$", True),
    "alamat surel": (r"^[^@\s]+@[^@\s]+\.[^@\s]+$", False),
}
"""Pola per jenis pengenal; nilai kedua menandai pola yang dicocokkan setelah pemisah dibuang."""

_NAMA_CURIGA = (
    "nik",
    "nama",
    "telepon",
    "telp",
    "no_hp",
    "nomor_hp",
    "ponsel",
    "surel",
    "email",
    "alamat",
    "no_kk",
    "nkk",
)


class Keparahan(StrEnum):
    """Keparahan temuan pemindai."""

    GALAT = "galat"
    PERINGATAN = "peringatan"


@dataclass(frozen=True, slots=True)
class Temuan:
    """Satu temuan pemindai."""

    kolom: str
    keparahan: Keparahan
    pesan: str


def cocokkan_kolom(data: pl.DataFrame, kebijakan: Kebijakan) -> None:
    """Pastikan kolom data dan kolom kebijakan sama persis."""
    dinyatakan = {k.nama for k in kebijakan.kolom}
    ada = set(data.columns)
    asing = sorted(ada - dinyatakan)
    if asing:
        daftar = ", ".join(asing)
        msg = (
            f"kolom tanpa peran di kebijakan: {daftar}. Nyatakan setiap kolom; "
            "kolom yang tidak dinyatakan tidak pernah dirilis diam-diam"
        )
        raise GalatData(msg)
    hilang = [k.nama for k in kebijakan.kolom if k.nama not in ada]
    if hilang:
        daftar = ", ".join(hilang)
        msg = f"kolom yang dinyatakan di kebijakan tidak ada di data: {daftar}"
        raise GalatData(msg)


def _bersihkan(kolom: str) -> pl.Expr:
    return pl.col(kolom).cast(pl.String).str.replace_all(r"[\s\-().]", "")


def pindai(data: pl.DataFrame, kebijakan: Kebijakan) -> tuple[Temuan, ...]:
    """Periksa kolom non-identitas dari pola pengenal langsung."""
    cocokkan_kolom(data, kebijakan)
    temuan: list[Temuan] = []
    n = data.height
    for dek in kebijakan.kolom:
        if dek.peran is Peran.IDENTITAS:
            continue
        isi = data.select(
            _bersihkan(dek.nama).alias("b"),
            pl.col(dek.nama).cast(pl.String).str.strip_chars().alias("a"),
        ).drop_nulls()
        if isi.height == 0:
            continue
        for jenis, (pola, bersih) in _POLA.items():
            seri = isi.get_column("b" if bersih else "a")
            rata = seri.str.contains(pola).mean()
            proporsi = float(rata) if isinstance(rata, (int, float)) else 0.0
            if proporsi >= AMBANG_POLA:
                temuan.append(
                    Temuan(
                        kolom=dek.nama,
                        keparahan=Keparahan.GALAT,
                        pesan=(
                            f"{proporsi:.0%} nilai menyerupai {jenis}; nyatakan kolom ini "
                            "sebagai identitas agar dibuang"
                        ),
                    )
                )
        nama_kecil = dek.nama.lower()
        if any(c in nama_kecil for c in _NAMA_CURIGA):
            temuan.append(
                Temuan(
                    kolom=dek.nama,
                    keparahan=Keparahan.PERINGATAN,
                    pesan="nama kolom lazim untuk pengenal langsung; periksa kembali perannya",
                )
            )
        if dek.peran is Peran.LAIN and n >= REKAMAN_MIN_UNIK:
            unik = isi.get_column("a").n_unique() / n
            if unik >= AMBANG_UNIK:
                temuan.append(
                    Temuan(
                        kolom=dek.nama,
                        keparahan=Keparahan.PERINGATAN,
                        pesan=(
                            f"{unik:.0%} nilai berbeda satu sama lain sehingga hampir menunjuk "
                            "satu rekaman; pertimbangkan peran kuasi atau identitas"
                        ),
                    )
                )
    return tuple(temuan)


def ada_galat(temuan: tuple[Temuan, ...]) -> bool:
    """Benar bila ada temuan berkeparahan galat."""
    return any(t.keparahan is Keparahan.GALAT for t in temuan)
