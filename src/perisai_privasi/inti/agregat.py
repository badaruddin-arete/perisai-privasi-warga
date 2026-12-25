"""Tabel hitungan yang dirilis dengan privasi diferensial.

Setiap warga menyumbang tepat satu rekaman ke tepat satu sel, sehingga
menambah atau membuang satu orang mengubah tabel hitungan paling banyak 1 pada
satu sel: sensitivitasnya 1 dan skala derau Laplace diskret adalah ``1/ε``.

Seluruh sel dari hasil kali domain dirilis, termasuk sel bernilai nol. Domain
diambil dari kebijakan, bukan dari data, karena daftar kategori yang muncul di
data sudah membocorkan keberadaan seseorang dengan kategori langka.
Pembulatan ke nol untuk hitungan negatif adalah pascaproses dan tidak mengurangi
jaminan privasi, tetapi membuat sel kecil sedikit bias ke atas.
"""

from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import TYPE_CHECKING

import polars as pl

from perisai_privasi.inti.dp import AkuntanPrivasi, laplace_diskret, margin_galat
from perisai_privasi.inti.galat import GalatData

if TYPE_CHECKING:
    from fractions import Fraction

    from perisai_privasi.inti.dp import SumberAcak
    from perisai_privasi.inti.kebijakan import Kebijakan, TabelAgregat


@dataclass(frozen=True, slots=True)
class TabelTerlindungi:
    """Tabel hitungan berderau yang siap dirilis."""

    nama: str
    kelompok: tuple[str, ...]
    epsilon: Fraction
    skala: Fraction
    margin_95: int
    sel: tuple[tuple[tuple[str, ...], int], ...]

    def ke_dataframe(self) -> pl.DataFrame:
        """Tabel sebagai DataFrame dengan kolom pengelompok dan ``jumlah``."""
        kolom = [
            pl.Series(k, [s[0][i] for s in self.sel], dtype=pl.String)
            for i, k in enumerate(self.kelompok)
        ]
        kolom.append(pl.Series("jumlah", [s[1] for s in self.sel], dtype=pl.Int64))
        return pl.DataFrame(kolom)


def hitung_sebenarnya(
    data: pl.DataFrame, kebijakan: Kebijakan, tabel: TabelAgregat
) -> dict[tuple[str, ...], int]:
    """Hitungan tanpa derau untuk setiap sel domain; tidak pernah dirilis."""
    kelompok = list(tabel.kelompok)
    for kolom in kelompok:
        domain = kebijakan.cari(kolom).domain or ()
        seri = data.get_column(kolom).cast(pl.String)
        asing = seri.filter(~seri.is_in(list(domain)) | seri.is_null()).unique().head(3)
        if asing.len():
            contoh = ", ".join(repr(v) for v in asing.to_list())
            msg = f"kolom '{kolom}' berisi nilai di luar domain kebijakan: {contoh}"
            raise GalatData(msg)
    hitung = data.group_by(kelompok).len("n").with_columns(pl.col(kelompok).cast(pl.String))
    nyata = {tuple(str(v) for v in b[:-1]): int(b[-1]) for b in hitung.iter_rows()}
    domains = [kebijakan.cari(k).domain or () for k in kelompok]
    return {sel: nyata.get(sel, 0) for sel in itertools.product(*domains)}


def lindungi(
    data: pl.DataFrame,
    kebijakan: Kebijakan,
    acak: SumberAcak,
) -> tuple[tuple[TabelTerlindungi, ...], AkuntanPrivasi]:
    """Rilis semua tabel kebijakan dengan derau Laplace diskret."""
    if kebijakan.epsilon_total is None or not kebijakan.tabel:
        msg = "kebijakan tidak memuat bagian [privasi_diferensial]"
        raise GalatData(msg)
    akuntan = AkuntanPrivasi(total=kebijakan.epsilon_total)
    hasil: list[TabelTerlindungi] = []
    for tabel in kebijakan.tabel:
        nyata = hitung_sebenarnya(data, kebijakan, tabel)
        akuntan.belanjakan(tabel.nama, tabel.epsilon)
        skala = 1 / tabel.epsilon
        sel = tuple((kunci, max(0, n + laplace_diskret(skala, acak))) for kunci, n in nyata.items())
        hasil.append(
            TabelTerlindungi(
                nama=tabel.nama,
                kelompok=tabel.kelompok,
                epsilon=tabel.epsilon,
                skala=skala,
                margin_95=margin_galat(skala),
                sel=sel,
            )
        )
    return tuple(hasil), akuntan
