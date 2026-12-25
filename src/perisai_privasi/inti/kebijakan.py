"""Kebijakan rilis: peran setiap kolom, syarat privasi, dan anggaran epsilon.

Kebijakan ditulis dalam TOML dan dibaca secara *fail-closed*: setiap kolom data
wajib dinyatakan perannya, kunci yang tidak dikenal ditolak, dan setiap nilai
diperiksa jenis serta rentangnya. Modul ini hanya menerima kamus hasil
``tomllib``; pembacaan berkas ada di lapisan adaptor.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction
from typing import TYPE_CHECKING, Any

from perisai_privasi.inti.galat import GalatKebijakan
from perisai_privasi.inti.hierarki import (
    Hierarki,
    HierarkiInterval,
    HierarkiKategori,
    HierarkiSegmen,
    HierarkiTanggal,
    HierarkiTekan,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

EPSILON_MAKS = Fraction(10)
"""Batas atas epsilon per kebijakan; nilai lebih besar hampir tidak melindungi."""

SEL_MAKS = 100_000
"""Batas jumlah sel satu tabel agregat (hasil kali ukuran domain)."""


class Peran(StrEnum):
    """Peran kolom dalam rilis."""

    IDENTITAS = "identitas"
    """Pengenal langsung (NIK, nama, nomor telepon, alamat): selalu dibuang."""
    KUASI = "kuasi"
    """Kuasi-identifikasi yang dapat ditautkan ke sumber lain: digeneralisasi."""
    SENSITIF = "sensitif"
    """Atribut yang tidak boleh tersimpulkan untuk orang tertentu: diperiksa l-diversity."""
    LAIN = "lain"
    """Atribut lain yang dirilis apa adanya."""


@dataclass(frozen=True, slots=True)
class Kolom:
    """Deklarasi satu kolom."""

    nama: str
    peran: Peran
    hierarki: Hierarki | None = None
    domain: tuple[str, ...] | None = None
    keterangan: str = ""
    bobot: Fraction = Fraction(1)
    """Bobot kepentingan kolom kuasi dalam ukuran kehilangan informasi."""


@dataclass(frozen=True, slots=True)
class Syarat:
    """Syarat privasi rilis tingkat rekaman."""

    k: int
    l: int | None  # noqa: E741 - lambang baku pada l-diversity
    batas_supresi: Fraction


@dataclass(frozen=True, slots=True)
class TabelAgregat:
    """Satu tabel hitungan yang dirilis dengan privasi diferensial."""

    nama: str
    kelompok: tuple[str, ...]
    epsilon: Fraction


@dataclass(frozen=True, slots=True)
class Kebijakan:
    """Kebijakan rilis yang sudah divalidasi."""

    judul: str
    syarat: Syarat
    kolom: tuple[Kolom, ...]
    tabel: tuple[TabelAgregat, ...] = ()
    epsilon_total: Fraction | None = None

    def nama_berperan(self, peran: Peran) -> tuple[str, ...]:
        """Nama kolom dengan peran tertentu, sesuai urutan deklarasi."""
        return tuple(k.nama for k in self.kolom if k.peran is peran)

    @property
    def kuasi(self) -> tuple[str, ...]:
        """Kolom kuasi-identifikasi."""
        return self.nama_berperan(Peran.KUASI)

    @property
    def sensitif(self) -> tuple[str, ...]:
        """Kolom sensitif."""
        return self.nama_berperan(Peran.SENSITIF)

    @property
    def identitas(self) -> tuple[str, ...]:
        """Kolom pengenal langsung."""
        return self.nama_berperan(Peran.IDENTITAS)

    def cari(self, nama: str) -> Kolom:
        """Deklarasi kolom bernama ``nama``."""
        for k in self.kolom:
            if k.nama == nama:
                return k
        raise KeyError(nama)

    def hierarki(self, nama: str) -> Hierarki:
        """Hierarki kolom kuasi ``nama``."""
        h = self.cari(nama).hierarki
        if h is None:  # pragma: no cover - dijamin oleh validasi
            raise KeyError(nama)
        return h


# --- Pembantu validasi -------------------------------------------------------


def _tabel(nilai: object, lokasi: str) -> Mapping[str, Any]:
    if not isinstance(nilai, dict):
        raise GalatKebijakan(lokasi, "harus berupa tabel TOML")
    return nilai


def _kunci_dikenal(tabel: Mapping[str, Any], dikenal: set[str], lokasi: str) -> None:
    asing = sorted(set(tabel) - dikenal)
    if asing:
        daftar = ", ".join(asing)
        raise GalatKebijakan(lokasi, f"kunci tidak dikenal: {daftar}")


def _teks(nilai: object, lokasi: str, *, boleh_kosong: bool = False) -> str:
    if not isinstance(nilai, str) or (not boleh_kosong and not nilai.strip()):
        raise GalatKebijakan(lokasi, "harus berupa teks yang tidak kosong")
    return nilai


def _bulat(nilai: object, lokasi: str, minimum: int, maksimum: int) -> int:
    if isinstance(nilai, bool) or not isinstance(nilai, int):
        raise GalatKebijakan(lokasi, "harus berupa bilangan bulat")
    if not minimum <= nilai <= maksimum:
        raise GalatKebijakan(lokasi, f"harus di antara {minimum} dan {maksimum}")
    return nilai


def _pecahan(nilai: object, lokasi: str) -> Fraction:
    """Baca bilangan sebagai pecahan eksak: ``"1/2"``, ``"0.5"``, ``0.5``, atau ``1``."""
    if isinstance(nilai, bool):
        raise GalatKebijakan(lokasi, "harus berupa bilangan")
    try:
        if isinstance(nilai, int):
            return Fraction(nilai)
        if isinstance(nilai, float):
            return Fraction(repr(nilai))
        if isinstance(nilai, str):
            return Fraction(nilai.strip())
    except (ValueError, ZeroDivisionError):
        pass
    raise GalatKebijakan(lokasi, 'harus berupa bilangan, misalnya 0.5 atau "1/2"')


def _daftar_teks(nilai: object, lokasi: str) -> tuple[str, ...]:
    if not isinstance(nilai, list) or not nilai:
        raise GalatKebijakan(lokasi, "harus berupa daftar teks yang tidak kosong")
    hasil = tuple(_teks(v, f"{lokasi}[{i}]") for i, v in enumerate(nilai))
    if len(set(hasil)) != len(hasil):
        raise GalatKebijakan(lokasi, "berisi nilai ganda")
    return hasil


def _daftar_bulat_naik(nilai: object, lokasi: str) -> tuple[int, ...]:
    if not isinstance(nilai, list) or not nilai:
        raise GalatKebijakan(lokasi, "harus berupa daftar bilangan bulat yang tidak kosong")
    return tuple(_bulat(v, f"{lokasi}[{i}]", 1, 1_000_000) for i, v in enumerate(nilai))


# --- Hierarki ----------------------------------------------------------------


def _hierarki(nilai: object, lokasi: str) -> Hierarki:
    t = _tabel(nilai, lokasi)
    jenis = _teks(t.get("jenis"), f"{lokasi}.jenis")
    match jenis:
        case "tekan":
            _kunci_dikenal(t, {"jenis"}, lokasi)
            return HierarkiTekan()
        case "tanggal":
            _kunci_dikenal(t, {"jenis"}, lokasi)
            return HierarkiTanggal()
        case "interval":
            _kunci_dikenal(t, {"jenis", "lebar", "minimum"}, lokasi)
            lebar = _daftar_bulat_naik(t.get("lebar"), f"{lokasi}.lebar")
            for i in range(1, len(lebar)):
                if lebar[i] <= lebar[i - 1] or lebar[i] % lebar[i - 1]:
                    raise GalatKebijakan(
                        f"{lokasi}.lebar",
                        "setiap lebar harus lebih besar dan habis dibagi lebar sebelumnya "
                        "agar interval bersarang",
                    )
            minimum = _bulat(t.get("minimum", 0), f"{lokasi}.minimum", -1_000_000, 1_000_000)
            return HierarkiInterval(lebar=lebar, minimum=minimum)
        case "segmen":
            _kunci_dikenal(t, {"jenis", "simpan", "pemisah"}, lokasi)
            simpan = _daftar_bulat_naik(t.get("simpan"), f"{lokasi}.simpan")
            for i in range(1, len(simpan)):
                if simpan[i] >= simpan[i - 1]:
                    raise GalatKebijakan(
                        f"{lokasi}.simpan", "jumlah segmen yang disimpan harus menurun"
                    )
            pemisah = _teks(t.get("pemisah", "."), f"{lokasi}.pemisah")
            return HierarkiSegmen(simpan=simpan, pemisah=pemisah)
        case "kategori":
            _kunci_dikenal(t, {"jenis", "tingkat"}, lokasi)
            return _hierarki_kategori(t.get("tingkat"), f"{lokasi}.tingkat")
        case _:
            raise GalatKebijakan(
                f"{lokasi}.jenis",
                f"jenis '{jenis}' tidak dikenal; pilih tekan, tanggal, interval, segmen, "
                "atau kategori",
            )


def _hierarki_kategori(nilai: object, lokasi: str) -> HierarkiKategori:
    if not isinstance(nilai, list) or not nilai:
        raise GalatKebijakan(lokasi, "harus berupa daftar tabel pemetaan yang tidak kosong")
    tingkat: list[dict[str, str]] = []
    for i, peta in enumerate(nilai):
        t = _tabel(peta, f"{lokasi}[{i}]")
        if not t:
            raise GalatKebijakan(f"{lokasi}[{i}]", "pemetaan tidak boleh kosong")
        tingkat.append(
            {_teks(a, f"{lokasi}[{i}]"): _teks(b, f"{lokasi}[{i}].{a}") for a, b in t.items()}
        )
    for i in range(1, len(tingkat)):
        hilang = sorted(set(tingkat[i - 1].values()) - set(tingkat[i]))
        if hilang:
            daftar = ", ".join(hilang)
            raise GalatKebijakan(
                f"{lokasi}[{i}]", f"kelompok dari tingkat sebelumnya belum dipetakan: {daftar}"
            )
    return HierarkiKategori(tingkat=tuple(tingkat))


# --- Kebijakan ---------------------------------------------------------------


def _kolom(nama: str, nilai: object) -> Kolom:
    lokasi = f"kolom.{nama}"
    t = _tabel(nilai, lokasi)
    _kunci_dikenal(t, {"peran", "hierarki", "domain", "keterangan", "bobot"}, lokasi)
    teks_peran = _teks(t.get("peran"), f"{lokasi}.peran")
    try:
        peran = Peran(teks_peran)
    except ValueError:
        raise GalatKebijakan(
            f"{lokasi}.peran",
            f"peran '{teks_peran}' tidak dikenal; pilih identitas, kuasi, sensitif, atau lain",
        ) from None
    hierarki: Hierarki | None = None
    if peran is Peran.KUASI:
        if "hierarki" not in t:
            raise GalatKebijakan(f"{lokasi}.hierarki", "wajib ada untuk kolom kuasi")
        hierarki = _hierarki(t["hierarki"], f"{lokasi}.hierarki")
    elif "hierarki" in t:
        raise GalatKebijakan(f"{lokasi}.hierarki", "hanya boleh ada pada kolom kuasi")
    domain: tuple[str, ...] | None = None
    if "domain" in t:
        if peran is Peran.IDENTITAS:
            raise GalatKebijakan(f"{lokasi}.domain", "kolom identitas tidak boleh diagregasi")
        domain = _daftar_teks(t["domain"], f"{lokasi}.domain")
    keterangan = _teks(t.get("keterangan", ""), f"{lokasi}.keterangan", boleh_kosong=True)
    bobot = Fraction(1)
    if "bobot" in t:
        if peran is not Peran.KUASI:
            raise GalatKebijakan(f"{lokasi}.bobot", "hanya boleh ada pada kolom kuasi")
        bobot = _pecahan(t["bobot"], f"{lokasi}.bobot")
        if not Fraction(0) < bobot <= 100:
            raise GalatKebijakan(f"{lokasi}.bobot", "harus lebih dari 0 dan paling besar 100")
    return Kolom(
        nama=nama,
        peran=peran,
        hierarki=hierarki,
        domain=domain,
        keterangan=keterangan,
        bobot=bobot,
    )


def _syarat(nilai: object) -> Syarat:
    t = _tabel(nilai, "syarat")
    _kunci_dikenal(t, {"k", "l", "batas_supresi"}, "syarat")
    if "k" not in t:
        raise GalatKebijakan("syarat.k", "wajib ada")
    k = _bulat(t["k"], "syarat.k", 2, 1_000)
    l = _bulat(t["l"], "syarat.l", 2, k) if "l" in t else None  # noqa: E741
    batas = _pecahan(t.get("batas_supresi", 0), "syarat.batas_supresi")
    if not Fraction(0) <= batas <= Fraction(1, 2):
        raise GalatKebijakan("syarat.batas_supresi", "harus di antara 0 dan 0.5")
    return Syarat(k=k, l=l, batas_supresi=batas)


def _privasi_diferensial(
    nilai: object, kolom: Mapping[str, Kolom]
) -> tuple[tuple[TabelAgregat, ...], Fraction]:
    lokasi = "privasi_diferensial"
    t = _tabel(nilai, lokasi)
    _kunci_dikenal(t, {"epsilon_total", "tabel"}, lokasi)
    if "epsilon_total" not in t:
        raise GalatKebijakan(f"{lokasi}.epsilon_total", "wajib ada agar anggaran tercatat")
    total = _pecahan(t["epsilon_total"], f"{lokasi}.epsilon_total")
    if not Fraction(0) < total <= EPSILON_MAKS:
        raise GalatKebijakan(
            f"{lokasi}.epsilon_total", f"harus lebih dari 0 dan paling besar {EPSILON_MAKS}"
        )
    daftar = t.get("tabel")
    if not isinstance(daftar, list) or not daftar:
        raise GalatKebijakan(f"{lokasi}.tabel", "harus berisi paling sedikit satu tabel")
    tabel: list[TabelAgregat] = []
    for i, isi in enumerate(daftar):
        lok = f"{lokasi}.tabel[{i}]"
        ti = _tabel(isi, lok)
        _kunci_dikenal(ti, {"nama", "kelompok", "epsilon"}, lok)
        nama = _teks(ti.get("nama"), f"{lok}.nama")
        if any(ada.nama == nama for ada in tabel):
            raise GalatKebijakan(f"{lok}.nama", f"nama tabel '{nama}' sudah dipakai")
        kelompok = _daftar_teks(ti.get("kelompok"), f"{lok}.kelompok")
        sel = 1
        for nama_kolom in kelompok:
            dek = kolom.get(nama_kolom)
            if dek is None:
                raise GalatKebijakan(f"{lok}.kelompok", f"kolom '{nama_kolom}' tidak dinyatakan")
            if dek.domain is None:
                raise GalatKebijakan(
                    f"kolom.{nama_kolom}.domain",
                    "wajib ada untuk kolom pengelompok tabel agregat; domain yang diambil "
                    "dari data membocorkan keberadaan kategori",
                )
            sel *= len(dek.domain)
        if sel > SEL_MAKS:
            raise GalatKebijakan(
                f"{lok}.kelompok", f"tabel memiliki {sel} sel; batasnya {SEL_MAKS}"
            )
        epsilon = _pecahan(ti.get("epsilon"), f"{lok}.epsilon")
        if epsilon <= 0:
            raise GalatKebijakan(f"{lok}.epsilon", "harus lebih dari 0")
        tabel.append(TabelAgregat(nama=nama, kelompok=kelompok, epsilon=epsilon))
    terpakai = sum((x.epsilon for x in tabel), Fraction(0))
    if terpakai > total:
        raise GalatKebijakan(
            f"{lokasi}.tabel",
            f"jumlah epsilon tabel ({terpakai}) melebihi epsilon_total ({total})",
        )
    return tuple(tabel), total


def baca_kebijakan(isi: Mapping[str, Any]) -> Kebijakan:
    """Validasi kamus hasil ``tomllib.loads`` menjadi :class:`Kebijakan`."""
    _kunci_dikenal(isi, {"judul", "syarat", "kolom", "privasi_diferensial"}, "(akar)")
    judul = _teks(isi.get("judul"), "judul")
    if "syarat" not in isi:
        raise GalatKebijakan("syarat", "wajib ada")
    syarat = _syarat(isi["syarat"])
    tabel_kolom = _tabel(isi.get("kolom"), "kolom")
    if not tabel_kolom:
        raise GalatKebijakan("kolom", "harus menyatakan paling sedikit satu kolom")
    kolom = tuple(_kolom(nama, nilai) for nama, nilai in tabel_kolom.items())
    if not any(k.peran is Peran.KUASI for k in kolom):
        raise GalatKebijakan("kolom", "paling sedikit satu kolom harus berperan kuasi")
    if syarat.l is not None and not any(k.peran is Peran.SENSITIF for k in kolom):
        raise GalatKebijakan(
            "syarat.l", "l-diversity membutuhkan paling sedikit satu kolom sensitif"
        )
    tabel: tuple[TabelAgregat, ...] = ()
    total: Fraction | None = None
    if "privasi_diferensial" in isi:
        tabel, total = _privasi_diferensial(isi["privasi_diferensial"], {k.nama: k for k in kolom})
    return Kebijakan(judul=judul, syarat=syarat, kolom=kolom, tabel=tabel, epsilon_total=total)
