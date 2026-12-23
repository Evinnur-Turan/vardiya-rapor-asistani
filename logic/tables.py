"""ORM nesnelerini ekranda ve raporda kullanılan tablolara çevirir."""
from __future__ import annotations

from datetime import date

import pandas as pd

from database.constants import GUNLER


def izin_durumu(izin, gun: date) -> str:
    if izin.baslangic > gun:
        return "Planlanan"
    return "Aktif" if gun < izin.ise_donus else "Geçmiş"


def personel_df(personeller) -> pd.DataFrame:
    return pd.DataFrame(
        [{"Sicil No": p.sicil_no, "Ad Soyad": p.ad_soyad, "Görev": p.gorev,
          "Hat": p.uretim_hatti, "Vardiya": p.vardiya,
          "Hafta Tatili": GUNLER[p.hafta_tatili],
          "Kritik": "Evet" if p.kritik else "Hayır",
          "Aktif": "Evet" if p.aktif else "Hayır", "İşe Giriş": p.ise_giris}
         for p in personeller],
        columns=["Sicil No", "Ad Soyad", "Görev", "Hat", "Vardiya",
                 "Hafta Tatili", "Kritik", "Aktif", "İşe Giriş"])


def izin_df(izinler, personeller, gun: date) -> pd.DataFrame:
    kisi = {p.id: p for p in personeller}
    satirlar = []
    for z in sorted(izinler, key=lambda z: z.baslangic, reverse=True):
        p = kisi[z.personel_id]
        satirlar.append({
            "Durum": izin_durumu(z, gun), "Sicil No": p.sicil_no,
            "Ad Soyad": p.ad_soyad, "Hat": p.uretim_hatti,
            "Vardiya": p.vardiya, "Tür": z.tur, "Başlangıç": z.baslangic,
            "Bitiş": z.bitis, "Takvim Günü": z.takvim_gun,
            "Net Gün": z.net_gun, "İşe Dönüş": z.ise_donus,
            "Açıklama": z.aciklama})
    return pd.DataFrame(satirlar, columns=[
        "Durum", "Sicil No", "Ad Soyad", "Hat", "Vardiya", "Tür", "Başlangıç",
        "Bitiş", "Takvim Günü", "Net Gün", "İşe Dönüş", "Açıklama"])


def sorun_df(sorunlar) -> pd.DataFrame:
    alanlar = {
        "No": "id", "Tarih": "tarih", "Vardiya": "vardiya",
        "Hat": "uretim_hatti", "Kategori": "kategori", "Başlık": "baslik",
        "Açıklama": "aciklama", "Kök Neden": "kok_neden", "Çözüm": "cozum",
        "Durum": "durum", "Duruş (dk)": "durus_dakika"}
    sirali = sorted(sorunlar, key=lambda s: (s.tarih, s.id), reverse=True)
    return pd.DataFrame(
        [{b: getattr(s, a) for b, a in alanlar.items()} for s in sirali],
        columns=list(alanlar))
