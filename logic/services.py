"""Veritabanına okuma/yazma işlemleri."""
from __future__ import annotations

from sqlalchemy import select

from database.constants import DURUM_COZULDU
from database.models import IzinKaydi, Personel, VardiyaSorunu


def tum_veriler(oturum):
    """(personeller, izinler, sorunlar) listelerini döndürür."""
    return tuple(
        list(oturum.scalars(sorgu)) for sorgu in (
            select(Personel).order_by(Personel.ad_soyad),
            select(IzinKaydi),
            select(VardiyaSorunu),
        ))


def izin_ekle(oturum, **alanlar) -> None:
    """Aynı personelin tarihleri kesişen izni varsa ValueError verir."""
    # Personel satırını kilitle: eşzamanlı çift kayıt önlenir (PostgreSQL)
    oturum.execute(select(Personel.id)
                   .where(Personel.id == alanlar["personel_id"])
                   .with_for_update())
    kesisen = oturum.scalars(select(IzinKaydi).where(
        IzinKaydi.personel_id == alanlar["personel_id"],
        IzinKaydi.baslangic <= alanlar["bitis"],
        IzinKaydi.bitis >= alanlar["baslangic"])).first()
    if kesisen:
        raise ValueError(
            f"Bu personelin {kesisen.baslangic:%d.%m.%Y} - "
            f"{kesisen.bitis:%d.%m.%Y} tarihli izni ile çakışıyor.")
    oturum.add(IzinKaydi(**alanlar))


def sorun_ekle(oturum, **alanlar) -> None:
    oturum.add(VardiyaSorunu(**alanlar))


def sorun_kapat(oturum, sorun_id: int, kok_neden: str, cozum: str) -> None:
    sorun = oturum.get(VardiyaSorunu, sorun_id)
    if sorun is None:
        raise ValueError("Kayıt bulunamadı.")
    sorun.kok_neden, sorun.cozum = kok_neden, cozum
    sorun.durum = DURUM_COZULDU


def toplu_ekle(oturum, tur: str, kayitlar: list[dict]) -> None:
    model = Personel if tur == "Personel" else VardiyaSorunu
    oturum.add_all([model(**k) for k in kayitlar])
