"""Pembacaan dan penulisan berkas dengan batas ukuran dan penjaga injeksi formula."""

from __future__ import annotations

import io
import tomllib
from typing import TYPE_CHECKING

import polars as pl

from perisai_privasi.inti.galat import GalatData, GalatKebijakan
from perisai_privasi.inti.kebijakan import Kebijakan, baca_kebijakan

if TYPE_CHECKING:
    from pathlib import Path

BATAS_DATA = 200 * 1024 * 1024
"""Ukuran berkas CSV terbesar yang diterima, dalam bita."""

BATAS_KEBIJAKAN = 1024 * 1024
"""Ukuran berkas kebijakan terbesar yang diterima, dalam bita."""

_AWALAN_FORMULA = ("=", "+", "@", "\t", "\r")


def _baca_bita(jalur: Path, batas: int, jenis: str) -> bytes:
    if not jalur.is_file():
        msg = f"berkas {jenis} tidak ditemukan: {jalur}"
        raise GalatData(msg)
    ukuran = jalur.stat().st_size
    if ukuran > batas:
        msg = f"berkas {jenis} {jalur} berukuran {ukuran} bita; batasnya {batas} bita"
        raise GalatData(msg)
    return jalur.read_bytes()


def _teks_utf8(isi: bytes, jalur: Path) -> str:
    try:
        teks = isi.decode("utf-8")
    except UnicodeDecodeError as e:
        msg = f"{jalur} bukan UTF-8 (bita ke-{e.start}); simpan ulang sebagai CSV UTF-8"
        raise GalatData(msg) from None
    return teks.removeprefix("\ufeff")


def baca_csv(jalur: Path) -> pl.DataFrame:
    """Baca CSV UTF-8 dengan seluruh kolom sebagai teks.

    Kolom dibaca sebagai teks agar NIK, kode wilayah, dan nomor telepon tidak
    kehilangan nol di depan karena ditebak sebagai angka.
    """
    teks = _teks_utf8(_baca_bita(jalur, BATAS_DATA, "data"), jalur)
    try:
        data = pl.read_csv(io.StringIO(teks), infer_schema=False)
    except pl.exceptions.PolarsError as e:
        msg = f"{jalur} tidak dapat dibaca sebagai CSV: {e}"
        raise GalatData(msg) from None
    return data


def baca_kebijakan_berkas(jalur: Path) -> Kebijakan:
    """Baca dan validasi berkas kebijakan TOML."""
    teks = _teks_utf8(_baca_bita(jalur, BATAS_KEBIJAKAN, "kebijakan"), jalur)
    try:
        isi = tomllib.loads(teks)
    except tomllib.TOMLDecodeError as e:
        raise GalatKebijakan(str(jalur), f"TOML tidak sah: {e}") from None
    return baca_kebijakan(isi)


def aman_spreadsheet(data: pl.DataFrame) -> pl.DataFrame:
    """Netralkan sel teks yang akan dibaca sebagai formula oleh aplikasi spreadsheet.

    Sel yang diawali ``=``, ``+``, ``@``, tab, atau CR, serta ``-`` yang tidak
    diikuti angka, diberi awalan tanda kutip tunggal. Bilangan negatif tidak
    diubah.
    """
    ekspresi = []
    for nama, tipe in data.schema.items():
        if tipe != pl.String:
            continue
        kolom = pl.col(nama)
        berbahaya = kolom.str.starts_with(_AWALAN_FORMULA[0])
        for awalan in _AWALAN_FORMULA[1:]:
            berbahaya |= kolom.str.starts_with(awalan)
        berbahaya |= kolom.str.contains(r"^-[^0-9.]") | (kolom == "-")
        ekspresi.append(pl.when(berbahaya).then(pl.lit("'") + kolom).otherwise(kolom).alias(nama))
    return data.with_columns(ekspresi) if ekspresi else data


def tulis_csv(data: pl.DataFrame, jalur: Path) -> None:
    """Tulis CSV UTF-8 yang aman dibuka di aplikasi spreadsheet."""
    jalur.parent.mkdir(parents=True, exist_ok=True)
    aman_spreadsheet(data).write_csv(jalur)


def tulis_teks(isi: str, jalur: Path) -> None:
    """Tulis berkas teks UTF-8 dengan akhir baris LF."""
    jalur.parent.mkdir(parents=True, exist_ok=True)
    jalur.write_text(isi, encoding="utf-8", newline="\n")


def tulis_bita(isi: bytes, jalur: Path) -> None:
    """Tulis berkas biner."""
    jalur.parent.mkdir(parents=True, exist_ok=True)
    jalur.write_bytes(isi)
