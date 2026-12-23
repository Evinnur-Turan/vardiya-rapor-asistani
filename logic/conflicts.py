"""Kritik personel eksikliği (izin çakışması) tespiti."""
from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta


def kritik_eksikler(personeller, izinli_idler: set[int]) -> list[str]:
    """Hat + vardiya bazında riskli grupları uyarı metni olarak döndürür.

    Uyarı koşulu: aynı grupta 2 veya daha fazla kritik personel izinli
    ya da grubun hiçbir kritik personeli görevde değil.
    """
    gruplar = defaultdict(list)
    for p in personeller:
        if p.kritik and p.aktif:
            gruplar[(p.uretim_hatti, p.vardiya)].append(p)

    uyarilar = []
    for (hat, vardiya), ekip in sorted(gruplar.items()):
        yok = [p for p in ekip if p.id in izinli_idler]
        if len(yok) >= 2 or (yok and len(yok) == len(ekip)):
            adlar = ", ".join(p.ad_soyad for p in yok)
            uyarilar.append(
                f"{hat} / {vardiya} vardiyası: {len(yok)}/{len(ekip)} "
                f"kritik personel izinli ({adlar})."
            )
    return uyarilar


def izin_cakismasi(personeller, izinler, aday_id: int, baslangic: date,
                   ise_donus: date) -> list[tuple[date, date, str]]:
    """Yeni izin kaydedilirse oluşacak kritik eksikleri gün gün tarar.

    Dönüş: (ilk gün, son gün, uyarı metni) listesi.
    """
    aday = next((p for p in personeller if p.id == aday_id), None)
    if aday is None or not aday.kritik:
        return []
    ekip = [p for p in personeller
            if (p.uretim_hatti, p.vardiya) == (aday.uretim_hatti, aday.vardiya)]

    sonuc: list[tuple[date, date, str]] = []
    gun = baslangic
    while gun < ise_donus:
        izinli = {z.personel_id for z in izinler
                  if z.baslangic <= gun < z.ise_donus} | {aday_id}
        for mesaj in kritik_eksikler(ekip, izinli):
            # Ardışık günlerde aynı uyarı tek satırda birleşir
            if sonuc and sonuc[-1][2] == mesaj and sonuc[-1][1] == gun - timedelta(1):
                sonuc[-1] = (sonuc[-1][0], gun, mesaj)
            else:
                sonuc.append((gun, gun, mesaj))
        gun += timedelta(days=1)
    return sonuc
