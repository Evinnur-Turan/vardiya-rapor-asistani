"""Arayüzün kullandığı veri sorguları ve KPI hesapları."""
from __future__ import annotations

from datetime import date, timedelta

import pandas as pd
from sqlalchemy import select

from database.constants import DURUM_COZULDU
from database.models import IzinKaydi, Personel, VardiyaSorunu


def aktif_personel(oturum) -> list[Personel]:
    sorgu = select(Personel).where(Personel.aktif.is_(True))
    return list(oturum.scalars(sorgu.order_by(Personel.ad_soyad)))


def izinli_idler(oturum, gun: date) -> set[int]:
    """Verilen günde henüz işe dönmemiş (izindeki) personelin id'leri."""
    sorgu = (
        select(IzinKaydi.personel_id)
        .join(Personel)
        .where(Personel.aktif.is_(True),
               IzinKaydi.baslangic <= gun,
               IzinKaydi.ise_donus > gun)
    )
    return set(oturum.scalars(sorgu))


def sorun_tablosu(oturum, gun: date, gun_sayisi: int) -> pd.DataFrame:
    """Son `gun_sayisi` günün sorunlarını DataFrame olarak döndürür."""
    alanlar = ("tarih", "vardiya", "uretim_hatti", "kategori", "baslik",
               "durum", "durus_dakika", "cozum")
    sorgu = (
        select(*(getattr(VardiyaSorunu, a) for a in alanlar))
        .where(VardiyaSorunu.tarih > gun - timedelta(days=gun_sayisi),
               VardiyaSorunu.tarih <= gun)
        .order_by(VardiyaSorunu.tarih.desc(), VardiyaSorunu.id.desc())
    )
    return pd.DataFrame(oturum.execute(sorgu).all(), columns=list(alanlar))


def cozum_orani(df: pd.DataFrame) -> float:
    if df.empty:
        return 0.0
    return float((df["durum"] == DURUM_COZULDU).mean() * 100)
