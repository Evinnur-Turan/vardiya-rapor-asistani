"""SQLAlchemy 2.0 ORM modelleri. SQLite ve PostgreSQL ile uyumludur."""
from __future__ import annotations

from datetime import date, datetime, timezone

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from database.constants import DURUM_ACIK


def _simdi_utc() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    """Tüm modellerin ortak temel sınıfı."""


class Personel(Base):
    __tablename__ = "personel"
    __table_args__ = (
        CheckConstraint("hafta_tatili BETWEEN 0 AND 6", name="ck_hafta_tatili"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    sicil_no: Mapped[str] = mapped_column(String(20), unique=True)
    ad_soyad: Mapped[str] = mapped_column(String(100))
    gorev: Mapped[str] = mapped_column(String(60))
    uretim_hatti: Mapped[str] = mapped_column(String(40), index=True)
    vardiya: Mapped[str] = mapped_column(String(10), index=True)
    hafta_tatili: Mapped[int] = mapped_column(default=6)  # 6 = Pazar
    kritik: Mapped[bool] = mapped_column(default=False)
    aktif: Mapped[bool] = mapped_column(default=True)  # işten ayrılınca False
    ise_giris: Mapped[date]

    izinler: Mapped[list[IzinKaydi]] = relationship(
        back_populates="personel", cascade="all, delete-orphan"
    )


class IzinKaydi(Base):
    __tablename__ = "izin_kaydi"
    __table_args__ = (
        CheckConstraint("bitis >= baslangic", name="ck_izin_tarih"),
        Index("ix_izin_aralik", "baslangic", "ise_donus"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    personel_id: Mapped[int] = mapped_column(
        ForeignKey("personel.id", ondelete="CASCADE"), index=True
    )
    tur: Mapped[str] = mapped_column(String(30))
    baslangic: Mapped[date]
    bitis: Mapped[date]  # dahil
    takvim_gun: Mapped[int]
    net_gun: Mapped[float]  # yarım gün (arefe) için float
    ise_donus: Mapped[date]
    aciklama: Mapped[str] = mapped_column(Text, default="")
    olusturma: Mapped[datetime] = mapped_column(default=_simdi_utc)

    personel: Mapped[Personel] = relationship(back_populates="izinler")


class VardiyaSorunu(Base):
    __tablename__ = "vardiya_sorunu"
    __table_args__ = (
        CheckConstraint("durus_dakika >= 0", name="ck_durus"),
        Index("ix_sorun_tarih_vardiya", "tarih", "vardiya"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    tarih: Mapped[date]  # vardiyanın başladığı gün
    vardiya: Mapped[str] = mapped_column(String(10))
    uretim_hatti: Mapped[str] = mapped_column(String(40))
    kategori: Mapped[str] = mapped_column(String(40), index=True)
    baslik: Mapped[str] = mapped_column(String(150))
    aciklama: Mapped[str] = mapped_column(Text, default="")
    kok_neden: Mapped[str] = mapped_column(Text, default="")
    cozum: Mapped[str] = mapped_column(Text, default="")
    durum: Mapped[str] = mapped_column(String(10), default=DURUM_ACIK)
    durus_dakika: Mapped[int] = mapped_column(default=0)
    bildiren_id: Mapped[int | None] = mapped_column(
        ForeignKey("personel.id", ondelete="SET NULL")
    )
    olusturma: Mapped[datetime] = mapped_column(default=_simdi_utc)

    bildiren: Mapped[Personel | None] = relationship()
