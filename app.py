"""Vardiya Rapor Asistanı - Streamlit ana uygulaması.

Çalıştırma: streamlit run app.py
"""
import streamlit as st

from components.dashboard import dashboard_goster
from components.data_view import rapor_sayfalari, veri_sekmesi
from components.incident_view import sorun_sekmesi
from components.leave_view import izin_sekmesi
from components.login import giris_yapildi
from components.sidebar import yan_menu
from database.connection import demo_modu, get_engine, session_scope
from database.seed_data import demo_verisi_yukle
from logic.calendar_tr import bugun_tr
from logic.excel_io import excel_raporu
from logic.queries import aktif_personel, izinli_idler, sorun_tablosu
from logic.services import tum_veriler


@st.cache_resource
def ilk_kurulum() -> None:
    """Süreç başına bir kez: tabloları kurar, demo modunda boş DB'yi doldurur."""
    get_engine()
    if demo_modu():
        with session_scope() as oturum:
            demo_verisi_yukle(oturum)


def main() -> None:
    st.set_page_config(page_title="Vardiya Rapor Asistanı", page_icon="🏭",
                       layout="wide")
    if not giris_yapildi():
        return

    try:
        ilk_kurulum()
    except Exception as hata:
        # Ayrıntıda parola olabileceği için ekrana yalnızca hata türü yazılır
        st.error(f"Veritabanı hazırlanamadı ({type(hata).__name__}). "
                 "DATABASE_URL ayarını kontrol edin.")
        st.stop()

    gun_sayisi = yan_menu()
    bugun = bugun_tr()

    st.title("🏭 Vardiya Rapor Asistanı")
    st.caption(f"{bugun:%d.%m.%Y}")

    with session_scope() as oturum:
        personeller = aktif_personel(oturum)
        izinliler = izinli_idler(oturum, bugun)
        df = sorun_tablosu(oturum, bugun, gun_sayisi)
        tum_personel, izinler, sorunlar = tum_veriler(oturum)

    with st.sidebar:
        st.download_button(
            "📥 Tam Excel Raporu",
            excel_raporu(rapor_sayfalari(tum_personel, izinler, sorunlar,
                                         bugun)),
            file_name=f"vardiya_raporu_{bugun:%Y%m%d}.xlsx",
            on_click="ignore", width="stretch")

    ozet, izin, sorun, veri = st.tabs(
        ["📊 Özet Panel", "🗓️ İzin & Rapor", "🔧 Sorun & Devir Teslim",
         "📁 Veri Aktarımı"])
    with ozet:
        dashboard_goster(personeller, izinliler, df)
    with izin:
        izin_sekmesi(tum_personel, izinler, bugun)
    with sorun:
        sorun_sekmesi(tum_personel, izinler, sorunlar, bugun, gun_sayisi)
    with veri:
        veri_sekmesi(tum_personel, izinler, sorunlar, bugun)


if __name__ == "__main__":
    main()
