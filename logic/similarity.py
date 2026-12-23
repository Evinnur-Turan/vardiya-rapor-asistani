"""Akıllı çözüm önerisi: Türkçe metinler için hafif benzerlik araması."""
from __future__ import annotations

import re

from database.constants import DURUM_COZULDU

_KATLA = str.maketrans("çğıöşüâî", "cgiosuai")
_ETKISIZ = {
    "bir", "ve", "ile", "icin", "gibi", "sonra", "once", "cok", "daha", "olan",
    "oldu", "olarak", "var", "yok", "sorun", "sorunu", "ariza", "arizasi",
    "hata", "hatasi", "hat", "hatti", "vardiya", "goruldu", "veriyor",
}
ESIK = 0.45


def kelimeler(metin: str) -> list[str]:
    """Küçük harfe çevirir (İ/I kurallı), aksanları katlar, etkisizleri atar."""
    metin = metin.replace("İ", "i").replace("I", "ı").lower().translate(_KATLA)
    bulunan = re.findall(r"[a-z0-9]+", metin)
    return list(dict.fromkeys(
        k for k in bulunan if len(k) > 2 and k not in _ETKISIZ))


def _ayni_kok(a: str, b: str) -> bool:
    """Ek almış kelimeleri eşler: sensör/sensörü, bant/bandı, kayma/kayıyor."""
    if a == b:
        return True
    kisa = min(len(a), len(b))
    ortak = 0
    while ortak < kisa and a[ortak] == b[ortak]:
        ortak += 1
    return ortak >= 4 or (ortak >= 3 and kisa <= 4)


def _eslesen(kaynak: list[str], hedef: list[str]) -> int:
    return sum(any(_ayni_kok(k, h) for h in hedef) for k in kaynak)


def benzer_sorunlar(baslik: str, aciklama: str, sorunlar, kategori: str = "",
                    adet: int = 3) -> list[tuple[float, object]]:
    """Çözülmüş kayıtlar içinden en benzerleri (puan, kayıt) olarak döndürür."""
    sorgu = kelimeler(f"{baslik} {aciklama}")
    if not sorgu:
        return []
    # En yeni kayıt önce: aynı başlık+çözüm tekrarlarında güncel olan kalır
    adaylar, gorulen = [], set()
    for s in sorted(sorunlar, key=lambda s: s.tarih, reverse=True):
        if s.durum != DURUM_COZULDU or not s.cozum.strip():
            continue
        anahtar = (s.baslik.strip(), s.cozum.strip())
        if anahtar in gorulen:
            continue
        gorulen.add(anahtar)

        baslik_k = kelimeler(s.baslik)
        tum_k = kelimeler(f"{s.baslik} {s.aciklama} {s.kok_neden}")
        ortak = _eslesen(sorgu, tum_k)
        # Tek kelimelik tesadüfi eşleşmeleri ele
        if ortak < min(2, len(sorgu)):
            continue
        puan = max(ortak / len(sorgu),
                   _eslesen(baslik_k, sorgu) / max(len(baslik_k), 1))
        if puan >= ESIK:
            bonus = 0.05 if s.kategori == kategori else 0.0
            adaylar.append((min(puan + bonus, 1.0), s))
    return sorted(adaylar, key=lambda x: x[0], reverse=True)[:adet]
