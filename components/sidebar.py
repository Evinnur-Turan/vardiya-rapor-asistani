"""Yan menü: dönem filtresi, demo verisi yönetimi ve çıkış."""
import streamlit as st

from components.common import sayac
from database.connection import demo_modu, session_scope
from database.seed_data import demo_verisi_yukle


def yan_menu() -> int:
    """Yan menüyü çizer ve seçilen dönem uzunluğunu (gün) döndürür."""
    with st.sidebar:
        st.header("⚙️ Ayarlar")
        gun_sayisi = st.selectbox(
            "Rapor dönemi", (1, 7, 30), index=2,
            format_func=lambda g: "Bugün" if g == 1 else f"Son {g} gün",
        )
        if demo_modu():
            st.divider()
            st.caption("Demo modu: veriler sentetiktir.")
            onay = st.checkbox("Mevcut tüm kayıtlar silinsin")
            if st.button("Örnek Demo Verisi Yükle", disabled=not onay,
                         width="stretch"):
                with session_scope() as oturum:
                    demo_verisi_yukle(oturum, sifirla=True)
                # Eski personele ait form seçimleri temizlensin
                for ad in ("izin", "sorun", "yukleme"):
                    st.session_state[f"sayac_{ad}"] = sayac(ad) + 1
                st.success("Demo verisi yenilendi.")
        st.divider()
        if st.button("🚪 Çıkış", width="stretch"):
            del st.session_state["rol"]
            st.rerun()
    return gun_sayisi
