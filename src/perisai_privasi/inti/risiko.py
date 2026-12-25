"""Ukuran risiko identifikasi ulang dan penyingkapan atribut.

Kelas kesetaraan adalah kumpulan rekaman yang nilai kuasi-identifikasinya sama.
Penyerang yang tahu nilai kuasi-identifikasi seseorang (misalnya tanggal lahir,
jenis kelamin, dan desa) hanya dapat mempersempit tebakannya ke satu kelas,
sehingga peluang menebak rekaman yang benar paling besar ``1 / |kelas|``
(Sweeney, 2002). l-diversity menghitung jumlah nilai sensitif berbeda di setiap
kelas (Machanavajjhala dkk., 2007), dan jarak *t* mengukur seberapa jauh
sebaran nilai sensitif di satu kelas menyimpang dari sebaran seluruh tabel
(Li dkk., 2007).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import TYPE_CHECKING

import polars as pl

if TYPE_CHECKING:
    from collections.abc import Sequence


@dataclass(frozen=True, slots=True)
class RisikoSensitif:
    """Ukuran penyingkapan atribut untuk satu kolom sensitif."""

    kolom: str
    l_minimum: int
    """Jumlah nilai berbeda paling sedikit dalam satu kelas (l-diversity berbeda)."""
    l_entropi: float
    """``exp`` entropi terkecil antarkelas (l-diversity entropi)."""
    t_maksimum: float
    """Jarak variasi total terbesar antara sebaran kelas dan sebaran tabel."""
    kelas_homogen: int
    """Jumlah kelas yang seluruh anggotanya memiliki nilai sensitif yang sama."""


@dataclass(frozen=True, slots=True)
class Risiko:
    """Ringkasan risiko satu tabel terhadap satu set kuasi-identifikasi."""

    jumlah_rekaman: int
    jumlah_kelas: int
    k_minimum: int
    rekaman_unik: int
    rekaman_di_bawah_k: int
    k_acuan: int
    risiko_maksimum: float
    """Peluang terbesar menebak rekaman seseorang dengan benar (model jaksa)."""
    risiko_rata: float
    """Proporsi rekaman yang diperkirakan dapat ditebak dengan benar bila setiap orang diserang."""
    sensitif: tuple[RisikoSensitif, ...]

    @property
    def memenuhi_k(self) -> bool:
        """Benar bila setiap kelas berisi paling sedikit ``k_acuan`` rekaman."""
        return self.jumlah_rekaman > 0 and self.k_minimum >= self.k_acuan


def _sensitif(data: pl.DataFrame, kuasi: list[str], kolom: str) -> RisikoSensitif:
    hitung = data.group_by([*kuasi, kolom]).len("c")
    kelas = hitung.group_by(kuasi).agg(
        pl.col(kolom).n_unique().alias("l"),
        (
            -((pl.col("c") / pl.col("c").sum()) * (pl.col("c") / pl.col("c").sum()).log()).sum()
        ).alias("h"),
        pl.col("c").sum().alias("n"),
    )
    global_ = data.group_by(kolom).len("g").with_columns((pl.col("g") / data.height).alias("pg"))
    gabung = (
        hitung.join(kelas.select([*kuasi, "n"]), on=kuasi)
        .with_columns((pl.col("c") / pl.col("n")).alias("pk"))
        .select([*kuasi, kolom, "pk"])
    )
    # Jarak variasi total membutuhkan nilai yang absen di kelas (pk = 0): pasangkan
    # setiap kelas dengan seluruh nilai global.
    lengkap = (
        kelas.select(kuasi)
        .join(global_.select([kolom, "pg"]), how="cross")
        .join(gabung, on=[*kuasi, kolom], how="left")
        .with_columns(pl.col("pk").fill_null(0.0))
    )
    jarak = lengkap.group_by(kuasi).agg(((pl.col("pk") - pl.col("pg")).abs().sum() / 2).alias("t"))
    return RisikoSensitif(
        kolom=kolom,
        l_minimum=int(kelas.get_column("l").min()),  # type: ignore[arg-type]
        l_entropi=float(math.exp(float(kelas.get_column("h").min()))),  # type: ignore[arg-type]
        t_maksimum=float(jarak.get_column("t").max()),  # type: ignore[arg-type]
        kelas_homogen=int((kelas.get_column("l") == 1).sum()),
    )


def ukur(
    data: pl.DataFrame,
    kuasi: Sequence[str],
    sensitif: Sequence[str] = (),
    k_acuan: int = 2,
) -> Risiko:
    """Ukur risiko ``data`` terhadap kolom ``kuasi`` apa adanya.

    Nilai kosong diperlakukan sebagai satu nilai tersendiri, sama seperti
    penyerang yang mengetahui bahwa sel seseorang kosong.
    """
    kolom_kuasi = list(kuasi)
    n = data.height
    if n == 0:
        return Risiko(0, 0, 0, 0, 0, k_acuan, 0.0, 0.0, ())
    bersih = data.with_columns(
        [pl.col(c).cast(pl.String).fill_null("\x00") for c in [*kolom_kuasi, *sensitif]]
    )
    ukuran = bersih.group_by(kolom_kuasi).len("n").get_column("n")
    k_min = int(ukuran.min())  # type: ignore[arg-type]
    return Risiko(
        jumlah_rekaman=n,
        jumlah_kelas=ukuran.len(),
        k_minimum=k_min,
        rekaman_unik=int((ukuran == 1).sum()),
        rekaman_di_bawah_k=int(ukuran.filter(ukuran < k_acuan).sum()),
        k_acuan=k_acuan,
        risiko_maksimum=1.0 / k_min,
        risiko_rata=ukuran.len() / n,
        sensitif=tuple(_sensitif(bersih, kolom_kuasi, s) for s in sensitif),
    )
