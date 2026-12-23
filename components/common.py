"""Sekmelerin ortak yardımcıları."""
import streamlit as st


def sayac(ad: str) -> int:
    """Widget anahtarına eklenen sayaç; artınca alanlar temizlenir."""
    return st.session_state.setdefault(f"sayac_{ad}", 0)


def basarili_ve_yenile(ad: str, mesaj: str) -> None:
    """Mesajı saklar, alanları sıfırlar ve sayfayı yeniler.

    st.rerun istisna fırlattığı için veritabanı oturumu kapandıktan
    sonra çağrılmalıdır; aksi halde işlem geri alınır.
    """
    st.session_state[f"mesaj_{ad}"] = mesaj
    st.session_state[f"sayac_{ad}"] = sayac(ad) + 1
    st.rerun()


def mesaj_goster(ad: str) -> None:
    mesaj = st.session_state.pop(f"mesaj_{ad}", None)
    if mesaj:
        st.success(mesaj)
