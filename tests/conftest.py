from __future__ import annotations

import os
import random
import tomllib
from pathlib import Path
from typing import TYPE_CHECKING, Any

import pytest
from hypothesis import HealthCheck, settings

from perisai_privasi.inti.kebijakan import Kebijakan, baca_kebijakan
from perisai_privasi.inti.sintetis import buat_warga

if TYPE_CHECKING:
    import polars as pl

settings.register_profile(
    "ci", max_examples=150, deadline=None, suppress_health_check=[HealthCheck.too_slow]
)
settings.register_profile("bawaan", max_examples=60, deadline=None)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "bawaan"))

AKAR = Path(__file__).resolve().parents[1]


@pytest.fixture
def akar() -> Path:
    return AKAR


@pytest.fixture
def isi_kebijakan() -> dict[str, Any]:
    return tomllib.loads((AKAR / "data/contoh/kebijakan.toml").read_text("utf-8"))


@pytest.fixture
def kebijakan(isi_kebijakan: dict[str, Any]) -> Kebijakan:
    return baca_kebijakan(isi_kebijakan)


@pytest.fixture(scope="session")
def warga() -> pl.DataFrame:
    return buat_warga(800, random.Random(11))
