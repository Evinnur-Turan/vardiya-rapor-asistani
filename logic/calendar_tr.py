"""Türkiye resmi tatil motoru: net izin günü ve işe dönüş tarihi hesabı."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, timedelta
from functools import lru_cache
from zoneinfo import ZoneInfo


def bugun_tr() -> date:
    """Bulut sunucuları UTC çalıştığı için tarihi İstanbul saatine göre alır."""
    return datetime.now(ZoneInfo("Europe/Istanbul")).date()


@lru_cache(maxsize=32)
def yil_tatilleri(yil: int) -> tuple[dict[date, str], dict[date, str]]:
    """(tam gün tatiller, yarım gün tatiller) sözlüklerini döndürür."""
    import holidays

    tam = holidays.Turkey(years=yil, categories=("public",), language="tr")
    yarim = holidays.Turkey(years=yil, categories=("half_day",), language="tr")
    return dict(tam), dict(yarim)


@dataclass(frozen=True)
class IzinHesabi:
    takvim_gun: int
    net_gun: float
    ise_donus: date
    tatiller: tuple[tuple[date, str], ...]  # aralığa denk gelen resmi tatiller


def izin_hesapla(
    baslangic: date,
    bitis: date,
    hafta_tatili: int = 6,
    tatil_kaynagi=yil_tatilleri,
) -> IzinHesabi:
    """Başlangıç ve bitiş dahil izin süresini hesaplar.

    Hafta tatili ve tam gün resmi tatiller izinden düşülmez; yarım gün
    tatiller (arefe, 28 Ekim) 0,5 gün sayılır.
    """
    if bitis < baslangic:
        raise ValueError("Bitiş tarihi başlangıçtan önce olamaz.")
    if hafta_tatili not in range(7):
        raise ValueError("Hafta tatili 0 (Pazartesi) - 6 (Pazar) olmalıdır.")

    net = 0.0
    bulunan: list[tuple[date, str]] = []
    gun = baslangic
    while gun <= bitis:
        tam, yarim = tatil_kaynagi(gun.year)
        ad = tam.get(gun) or yarim.get(gun)
        if ad:
            bulunan.append((gun, ad))
        if gun.weekday() != hafta_tatili and gun not in tam:
            net += 0.5 if gun in yarim else 1.0
        gun += timedelta(days=1)

    # İşe dönüş: bitişten sonraki ilk çalışılan gün (yarım gün de sayılır)
    donus = bitis + timedelta(days=1)
    while donus.weekday() == hafta_tatili or donus in tatil_kaynagi(donus.year)[0]:
        donus += timedelta(days=1)

    return IzinHesabi(
        takvim_gun=(bitis - baslangic).days + 1,
        net_gun=net,
        ise_donus=donus,
        tatiller=tuple(bulunan),
    )
