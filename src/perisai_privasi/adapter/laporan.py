"""Laporan PDF dan PNG melalui Typst.

Templat ``templat/laporan.typ`` statis. Ringkasan dikirim sebagai satu string
JSON lewat ``sys.inputs`` dan diurai oleh Typst sendiri, sehingga tidak ada teks
masukan yang disambung ke dalam kode Typst. Fon dibawa paket ``typst`` dan fon
sistem diabaikan agar laporan sama di Windows, macOS, dan Linux.
"""

from __future__ import annotations

import datetime as dt
import json
from importlib import resources
from typing import TYPE_CHECKING, Literal

import typst

from perisai_privasi.inti.galat import GalatData
from perisai_privasi.inti.rujukan import RUJUKAN

if TYPE_CHECKING:
    from perisai_privasi.adapter.keluaran import Ringkasan

_BULAN = (
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
)  # fmt: skip


def tanggal_indonesia(tanggal: dt.date) -> str:
    """Tanggal panjang berbahasa Indonesia, misalnya ``20 Desember 2026``."""
    return f"{tanggal.day} {_BULAN[tanggal.month - 1]} {tanggal.year}"


def _templat() -> bytes:
    return resources.files("perisai_privasi.adapter").joinpath("templat/laporan.typ").read_bytes()


def susun(
    ringkasan: Ringkasan,
    tanggal: dt.date,
    bentuk: Literal["pdf", "png"] = "pdf",
) -> bytes:
    """Susun laporan anonimisasi sebagai PDF, atau halaman pertama sebagai PNG."""
    if ringkasan.get("jenis") != "anonimisasi":
        msg = "laporan PDF hanya tersedia untuk hasil anonimisasi"
        raise GalatData(msg)
    data = {
        **ringkasan,
        "tanggal": tanggal_indonesia(tanggal),
        "rujukan": [
            {"kutipan": r.kutipan, "judul": r.judul, "terbitan": r.terbitan, "doi": r.doi}
            for r in RUJUKAN.values()
        ],
    }
    waktu = dt.datetime.combine(tanggal, dt.time(), tzinfo=dt.UTC).timestamp()
    hasil: object = typst.compile(
        _templat(),
        format=bentuk,
        ppi=144 if bentuk == "png" else None,
        sys_inputs={"data": json.dumps(data, ensure_ascii=False)},
        ignore_system_fonts=True,
        timestamp=int(waktu),
    )
    # Typst mengembalikan daftar bita per halaman untuk PNG berhalaman banyak.
    if isinstance(hasil, list):
        hasil = hasil[0]
    if not isinstance(hasil, bytes):  # pragma: no cover - kontrak typst-py
        raise TypeError(type(hasil).__name__)
    return hasil
