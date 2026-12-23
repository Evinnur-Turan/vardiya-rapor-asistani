"""Veritabanı bağlantısı: yerelde SQLite, bulutta st.secrets ile PostgreSQL."""
from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import streamlit as st
from sqlalchemy import Engine, create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from database.models import Base
from logic.auth import demo_mu

YEREL_DB = Path(__file__).resolve().parent.parent / "vardiya.db"


def ayar_oku(anahtar: str, varsayilan=None):
    """st.secrets'tan değer okur; secrets dosyası yoksa varsayılanı döndürür."""
    try:
        return st.secrets.get(anahtar, varsayilan)
    except FileNotFoundError:
        return varsayilan


def veritabani_url() -> str:
    url = ayar_oku("DATABASE_URL")
    if not url:
        return f"sqlite:///{YEREL_DB.as_posix()}"
    # Sağlayıcıların verdiği kısa önekleri SQLAlchemy sürücüsüne çevir
    for onek in ("postgres://", "postgresql://"):
        if url.startswith(onek):
            return "postgresql+psycopg2://" + url[len(onek):]
    return url


def demo_modu() -> bool:
    return demo_mu(ayar_oku("DEMO_MODE"), bool(ayar_oku("DATABASE_URL")))


@st.cache_resource
def get_engine() -> Engine:
    """Süreç başına tek motor oluşturur ve eksik tabloları kurar."""
    url = veritabani_url()
    sqlite = url.startswith("sqlite")
    engine = create_engine(
        url,
        pool_pre_ping=True,  # kopmuş bulut bağlantılarını yeniler
        connect_args={"check_same_thread": False} if sqlite else {},
    )
    if sqlite:
        # SQLite'ta yabancı anahtar kontrolü varsayılan olarak kapalıdır
        @event.listens_for(engine, "connect")
        def _fk_ac(dbapi_conn, _kayit):
            dbapi_conn.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    return engine


@contextmanager
def session_scope() -> Iterator[Session]:
    """Başarıda commit, hatada rollback yapan oturum."""
    fabrika = sessionmaker(bind=get_engine(), expire_on_commit=False)
    with fabrika.begin() as oturum:
        yield oturum
