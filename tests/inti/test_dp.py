from __future__ import annotations

import math
import random
from collections import Counter
from fractions import Fraction

import pytest
from hypothesis import given
from hypothesis import strategies as st

from perisai_privasi.inti.dp import (
    AkuntanPrivasi,
    bernoulli,
    bernoulli_exp,
    laplace_diskret,
    margin_galat,
    peluang_laplace_diskret,
)
from perisai_privasi.inti.galat import GalatAnggaran


def test_bernoulli_tepi_dan_rentang() -> None:
    acak = random.Random(1)
    assert not any(bernoulli(Fraction(0), acak) for _ in range(200))
    assert all(bernoulli(Fraction(1), acak) for _ in range(200))
    with pytest.raises(ValueError, match="di luar"):
        bernoulli(Fraction(3, 2), acak)


@pytest.mark.parametrize("gamma", [Fraction(0), Fraction(1, 3), Fraction(1), Fraction(5, 2)])
def test_bernoulli_exp_sesuai_peluang(gamma: Fraction) -> None:
    acak = random.Random(2026)
    n = 40_000
    sukses = sum(bernoulli_exp(gamma, acak) for _ in range(n))
    p = math.exp(-float(gamma))
    galat_baku = math.sqrt(p * (1 - p) / n) or 1e-9
    assert abs(sukses / n - p) < 5 * galat_baku + 1e-9


def test_bernoulli_exp_gamma_negatif() -> None:
    with pytest.raises(ValueError, match="negatif"):
        bernoulli_exp(Fraction(-1), random.Random(0))


@pytest.mark.parametrize("skala", [Fraction(1), Fraction(2), Fraction(5, 2)])
def test_laplace_diskret_sesuai_fungsi_massa(skala: Fraction) -> None:
    acak = random.Random(7)
    n = 30_000
    hitung = Counter(laplace_diskret(skala, acak) for _ in range(n))
    # Uji khi-kuadrat pada nilai |x| <= 4 ditambah ekor; derajat bebas 9.
    sel = list(range(-4, 5))
    khi = 0.0
    for x in sel:
        harap = n * peluang_laplace_diskret(x, skala)
        khi += (hitung[x] - harap) ** 2 / harap
    ekor_harap = n * (1 - sum(peluang_laplace_diskret(x, skala) for x in sel))
    ekor = n - sum(hitung[x] for x in sel)
    khi += (ekor - ekor_harap) ** 2 / ekor_harap
    assert khi < 27.88  # kuantil 0,999 khi-kuadrat derajat bebas 9
    rata = sum(x * c for x, c in hitung.items()) / n
    assert abs(rata) < 0.1


def test_laplace_skala_tidak_positif() -> None:
    with pytest.raises(ValueError, match="positif"):
        laplace_diskret(Fraction(0), random.Random(0))


@given(
    st.fractions(min_value=Fraction(1, 10), max_value=Fraction(20)),
    st.sampled_from([0.9, 0.95, 0.99]),
)
def test_margin_galat_minimal(skala: Fraction, keyakinan: float) -> None:
    m = margin_galat(skala, keyakinan)
    q = math.exp(-1 / float(skala))

    def ekor(k: int) -> float:
        return 2 * q ** (k + 1) / (1 + q)

    assert ekor(m) <= 1 - keyakinan + 1e-12
    assert m == 0 or ekor(m - 1) > 1 - keyakinan - 1e-12


def test_margin_galat_keyakinan_salah() -> None:
    with pytest.raises(ValueError, match="keyakinan"):
        margin_galat(Fraction(1), 1.0)


def test_akuntan_menolak_melebihi_anggaran() -> None:
    akuntan = AkuntanPrivasi(total=Fraction(1))
    akuntan.belanjakan("a", Fraction(1, 2))
    akuntan.belanjakan("b", Fraction(1, 3))
    assert akuntan.sisa == Fraction(1, 6)
    with pytest.raises(GalatAnggaran, match="sisa anggaran 1/6 dari 1"):
        akuntan.belanjakan("c", Fraction(1, 5))
    with pytest.raises(ValueError, match="positif"):
        akuntan.belanjakan("d", Fraction(0))
    assert [n for n, _ in akuntan.catatan] == ["a", "b"]
