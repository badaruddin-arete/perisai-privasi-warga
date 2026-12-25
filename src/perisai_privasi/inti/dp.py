"""Privasi diferensial untuk hitungan: Laplace diskret dengan sampel eksak.

Mekanisme Laplace menambahkan derau berskala ``Δ/ε`` pada jawaban kueri
(Dwork dkk., 2017). Untuk hitungan, padanan bilangan bulatnya adalah Laplace
diskret (mekanisme geometrik dua sisi; Ghosh dkk., 2012) dengan peluang
``P(X = x) ∝ exp(-|x| / skala)``.

Implementasi derau berbasis bilangan titik mengambang dapat membocorkan data
lewat bit terendah hasil penjumlahan. Karena itu modul ini mengikuti algoritme
sampel eksak Canonne, Kamath, dan Steinke (2022): skala disimpan sebagai
pecahan rasional, setiap uji Bernoulli dikerjakan dengan bilangan bulat, dan
tidak ada operasi titik mengambang pada jalur pengambilan sampel.

Sumber acak diterima sebagai parameter. Rilis memakai
:class:`secrets.SystemRandom`; benih tetap hanya untuk pengujian dan
demonstrasi yang dapat diulang.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from fractions import Fraction
from typing import Protocol

from perisai_privasi.inti.galat import GalatAnggaran


class SumberAcak(Protocol):
    """Sumber bilangan bulat seragam, misalnya ``secrets.SystemRandom()``."""

    def randrange(self, stop: int, /) -> int:
        """Bilangan bulat seragam di ``[0, stop)``."""
        ...


def bernoulli(p: Fraction, acak: SumberAcak) -> bool:
    """Uji Bernoulli eksak dengan peluang rasional ``p`` di ``[0, 1]``."""
    if not Fraction(0) <= p <= Fraction(1):
        msg = f"peluang {p} di luar [0, 1]"
        raise ValueError(msg)
    return acak.randrange(p.denominator) < p.numerator


def bernoulli_exp(gamma: Fraction, acak: SumberAcak) -> bool:
    """Uji Bernoulli eksak dengan peluang ``exp(-gamma)`` untuk ``gamma >= 0``.

    Untuk ``gamma`` di ``[0, 1]`` dipakai deret pergantian tanda: ambil
    ``A_k ~ Bernoulli(gamma / k)`` sampai gagal, lalu hasilnya ganjil-genapnya
    ``k``. Untuk ``gamma > 1`` peluang dipecah menjadi ``exp(-1)`` berulang dan
    sisa pecahannya.
    """
    if gamma < 0:
        msg = f"gamma {gamma} negatif"
        raise ValueError(msg)
    if gamma <= 1:
        k = 1
        while bernoulli(gamma / k, acak):
            k += 1
        return k % 2 == 1
    for _ in range(math.floor(gamma)):
        if not bernoulli_exp(Fraction(1), acak):
            return False
    return bernoulli_exp(gamma - math.floor(gamma), acak)


def laplace_diskret(skala: Fraction, acak: SumberAcak) -> int:
    """Sampel eksak Laplace diskret dengan ``P(x) ∝ exp(-|x| / skala)``.

    Algoritme 2 Canonne, Kamath, dan Steinke (2022) dengan ``skala = t / s``.
    """
    if skala <= 0:
        msg = f"skala {skala} harus positif"
        raise ValueError(msg)
    t, s = skala.numerator, skala.denominator
    while True:
        u = acak.randrange(t)
        if not bernoulli_exp(Fraction(u, t), acak):
            continue
        v = 0
        while bernoulli_exp(Fraction(1), acak):
            v += 1
        y = (u + t * v) // s
        negatif = bernoulli(Fraction(1, 2), acak)
        if negatif and y == 0:
            continue
        return -y if negatif else y


def peluang_laplace_diskret(x: int, skala: Fraction) -> float:
    """Fungsi massa peluang Laplace diskret, untuk pelaporan dan pengujian."""
    q = math.exp(-1 / float(skala))
    return (1 - q) / (1 + q) * q ** abs(x)


def margin_galat(skala: Fraction, keyakinan: float = 0.95) -> int:
    """Bilangan bulat ``m`` terkecil dengan ``P(|X| <= m) >= keyakinan``.

    Untuk Laplace diskret berlaku ``P(|X| > m) = 2 q^(m+1) / (1 + q)`` dengan
    ``q = exp(-1/skala)``. Nilai ini hanya untuk laporan, bukan untuk sampel.
    """
    if not 0 < keyakinan < 1:
        msg = "keyakinan harus di antara 0 dan 1"
        raise ValueError(msg)
    q = math.exp(-1 / float(skala))
    target = 1 - keyakinan
    # 2 q^(m+1) / (1+q) <= target  <=>  m >= log(target (1+q) / 2) / log q - 1
    m = math.ceil(math.log(target * (1 + q) / 2) / math.log(q) - 1)
    return max(m, 0)


@dataclass(slots=True)
class AkuntanPrivasi:
    """Pencatat anggaran epsilon dengan komposisi berurutan.

    Setiap rilis dari data yang sama mengurangi anggaran. Jumlah epsilon semua
    rilis adalah jaminan privasi total (Dwork dkk., 2017).
    """

    total: Fraction
    catatan: list[tuple[str, Fraction]] = field(default_factory=list)

    @property
    def terpakai(self) -> Fraction:
        """Epsilon yang sudah dibelanjakan."""
        return sum((e for _, e in self.catatan), Fraction(0))

    @property
    def sisa(self) -> Fraction:
        """Epsilon yang belum dibelanjakan."""
        return self.total - self.terpakai

    def belanjakan(self, keperluan: str, epsilon: Fraction) -> None:
        """Catat pengeluaran atau tolak bila melebihi sisa anggaran."""
        if epsilon <= 0:
            msg = "epsilon harus positif"
            raise ValueError(msg)
        if epsilon > self.sisa:
            msg = (
                f"'{keperluan}' membutuhkan epsilon {epsilon}, sedangkan sisa anggaran "
                f"{self.sisa} dari {self.total}"
            )
            raise GalatAnggaran(msg)
        self.catatan.append((keperluan, epsilon))
