"""Rujukan ilmiah yang dipakai rancangan, laporan, dan situs.

DOI di sini diuji sama dengan ``CITATION.cff`` oleh ``tests/test_metadata.py``.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Rujukan:
    """Satu rujukan beserta alasan pemakaiannya."""

    kutipan: str
    judul: str
    terbitan: str
    doi: str
    dipakai_untuk: str

    @property
    def tautan(self) -> str:
        """URL DOI."""
        return f"https://doi.org/{self.doi}"


RUJUKAN: dict[str, Rujukan] = {
    "sweeney2002": Rujukan(
        "Sweeney (2002)",
        "k-Anonymity: A model for protecting privacy",
        "International Journal of Uncertainty, Fuzziness and Knowledge-Based Systems 10(5):557–570",
        "10.1142/S0218488502001648",
        "Definisi k-anonymity, kuasi-identifikasi, dan serangan penautan",
    ),
    "samarati2001": Rujukan(
        "Samarati (2001)",
        "Protecting respondents' identities in microdata release",
        "IEEE Transactions on Knowledge and Data Engineering 13(6):1010–1027",
        "10.1109/69.971193",
        "Generalisasi domain penuh, supresi, dan kisi generalisasi minimal",
    ),
    "machanavajjhala2007": Rujukan(
        "Machanavajjhala dkk. (2007)",
        "l-Diversity: Privacy beyond k-anonymity",
        "ACM Transactions on Knowledge Discovery from Data 1(1):3",
        "10.1145/1217299.1217302",
        "Serangan homogenitas dan syarat l nilai sensitif berbeda per kelas",
    ),
    "li2007": Rujukan(
        "Li, Li, dan Venkatasubramanian (2007)",
        "t-Closeness: Privacy beyond k-anonymity and l-diversity",
        "IEEE 23rd International Conference on Data Engineering, 106–115",
        "10.1109/ICDE.2007.367856",
        "Jarak sebaran sensitif kelas terhadap sebaran tabel (diukur, bukan syarat)",
    ),
    "rocher2019": Rujukan(
        "Rocher, Hendrickx, dan de Montjoye (2019)",
        "Estimating the success of re-identifications in incomplete datasets "
        "using generative models",
        "Nature Communications 10:3069",
        "10.1038/s41467-019-10933-3",
        "Penghapusan pengenal langsung dan pengambilan sampel tidak cukup "
        "mencegah identifikasi ulang",
    ),
    "dwork2017": Rujukan(
        "Dwork, McSherry, Nissim, dan Smith (2017)",
        "Calibrating noise to sensitivity in private data analysis",
        "Journal of Privacy and Confidentiality 7(3):17–51",
        "10.29012/jpc.v7i3.405",
        "Definisi privasi diferensial, sensitivitas, dan komposisi anggaran epsilon",
    ),
    "ghosh2012": Rujukan(
        "Ghosh, Roughgarden, dan Sundararajan (2012)",
        "Universally utility-maximizing privacy mechanisms",
        "SIAM Journal on Computing 41(6):1673–1693",
        "10.1137/09076828X",
        "Mekanisme geometrik (Laplace diskret) untuk hitungan bilangan bulat",
    ),
    "canonne2022": Rujukan(
        "Canonne, Kamath, dan Steinke (2022)",
        "Discrete Gaussian for differential privacy",
        "Journal of Privacy and Confidentiality 12(1)",
        "10.29012/jpc.784",
        "Algoritme sampel eksak Laplace diskret tanpa bilangan titik mengambang",
    ),
}
