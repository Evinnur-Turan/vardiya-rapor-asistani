"""Karşılama ve giriş ekranı."""
import streamlit as st

from database.connection import ayar_oku, demo_modu
from logic.auth import AZAMI_DENEME, pin_dogru

OZELLIKLER = (
    ("📊 Yönetici Paneli", "KPI kartları, duruş süresi ve arıza dağılımı"),
    ("🗓️ İzin & İşe Dönüş", "Resmi tatil ve arefeye duyarlı gün hesabı"),
    ("🔧 Devir Teslim", "Geçmiş çözüm önerisi ve paylaşıma hazır özet"),
)


def _giris_yap(rol: str) -> None:
    st.session_state["rol"] = rol
    st.rerun()


def _pin_formu(pin: str) -> None:
    deneme = st.session_state.setdefault("pin_deneme", 0)
    if deneme >= AZAMI_DENEME:
        st.error("Çok fazla hatalı deneme. Daha sonra tekrar deneyin.")
        return
    with st.form("pin_formu"):
        girilen = st.text_input("PIN", type="password", max_chars=32)
        gonder = st.form_submit_button("PIN ile Giriş", width="stretch")
    if gonder:
        if pin_dogru(girilen, pin):
            st.session_state["pin_deneme"] = 0
            _giris_yap("yetkili")
        st.session_state["pin_deneme"] = deneme + 1
        st.error("PIN hatalı.")


def giris_yapildi() -> bool:
    """Oturum açıksa True; değilse giriş ekranını çizer ve False döndürür."""
    if st.session_state.get("rol"):
        return True

    _, orta, _ = st.columns([1, 3, 1])
    with orta:
        st.title("🏭 Vardiya Rapor Asistanı")
        st.markdown("Üretim sahasında izin, arıza ve vardiya devir teslim "
                    "süreçlerini tek ekranda toplayan portföy projesi.")
        for baslik, metin in OZELLIKLER:
            with st.container(border=True):
                st.markdown(f"**{baslik}**  \n{metin}")

        pin = str(ayar_oku("APP_PIN", "") or "")
        if demo_modu():
            if st.button("🚀 Demo Modu ile Giriş Yap (Örnek Veriler Yüklü)",
                         type="primary", width="stretch"):
                _giris_yap("demo")
            st.caption("Tüm isim ve kayıtlar sentetiktir. Demo ortamı "
                       "ortaktır; gerçek kişisel veri girmeyin.")
            if pin:
                with st.expander("Yetkili girişi"):
                    _pin_formu(pin)
        elif pin:
            _pin_formu(pin)
        else:
            # Gerçek veri modunda PIN yoksa kimse içeri alınmaz
            st.error("Demo modu kapalı. Giriş için Secrets alanına APP_PIN "
                     "ekleyin.")
    return False
