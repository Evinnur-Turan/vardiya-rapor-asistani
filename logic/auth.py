"""Giriş kuralları (arayüzden bağımsız, test edilebilir)."""
from __future__ import annotations

import hmac

AZAMI_DENEME = 5


def pin_dogru(girilen: str, beklenen: str) -> bool:
    """Zamanlama saldırısına dayanıklı karşılaştırma; boş PIN asla geçmez."""
    if not beklenen:
        return False
    return hmac.compare_digest(girilen.encode(), beklenen.encode())


def demo_mu(deger, veritabani_tanimli: bool) -> bool:
    """DEMO_MODE yazılmamışsa: harici veritabanı varsa güvenli tarafta kal."""
    if deger is None:
        return not veritabani_tanimli
    return str(deger).strip().lower() in ("true", "1", "evet")
