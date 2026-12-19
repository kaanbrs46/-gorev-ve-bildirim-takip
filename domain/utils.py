"""Küçük yardımcılar: Türkçe karakterden bağımsız karşılaştırma ve tarih işlemleri."""
from datetime import date, datetime
from typing import Optional

_TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def normalize(text: str) -> str:
    """'Yüksek' -> 'yuksek', 'DEVAM_EDİYOR' -> 'devam-ediyor'."""
    return text.translate(_TR).strip().lower().replace("_", "-")


def parse_date(text: Optional[str]) -> Optional[date]:
    if text is None or text.strip() in ("", "-"):
        return None
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(text.strip(), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Geçersiz tarih: '{text}' (GG.AA.YYYY veya YYYY-AA-GG kullanın)")


def format_date(d: Optional[date]) -> str:
    return d.strftime("%d.%m.%Y") if d else "-"
