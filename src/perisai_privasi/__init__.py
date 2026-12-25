"""perisai-privasi-warga: penilai risiko dan penganonim data warga.

Paket ini menilai risiko identifikasi ulang pada data tabular tentang warga,
menganonimkannya dengan generalisasi dan supresi sampai memenuhi k-anonymity
dan l-diversity, lalu merilis tabel agregat dengan privasi diferensial.
"""

from perisai_privasi._versi import __version__

__all__ = ["__version__"]
