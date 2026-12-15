"""Ingat — memori lokal-first untuk agen AI.

Privat secara bawaan (semua data di file lokal), paham garis waktu
(fakta lama tidak ditimpa, hanya ditandai digantikan), dan memahami
pola kalimat Bahasa Indonesia.
"""

from .inti import GudangMemori

__version__ = "0.1.1"
__all__ = ["GudangMemori", "__version__"]
