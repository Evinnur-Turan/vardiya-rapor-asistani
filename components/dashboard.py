"""Yönetici özet paneli."""
import streamlit as st

from database.constants import VARDIYALAR
from logic.conflicts import kritik_eksikler
from logic.queries import cozum_orani


def dashboard_goster(personeller, izinliler: set[int], df) -> None:
    # Dar ekranda Streamlit sütunları kendiliğinden alt alta dizilir
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Görevde (izinli değil)", len(personeller) - len(izinliler),
              border=True)
    k2.metric("İzinli / Raporlu", len(izinliler), border=True)
    k3.metric("Toplam Duruş", f"{int(df['durus_dakika'].sum())} dk",
              border=True)
    k4.metric("Çözüm Oranı", f"%{cozum_orani(df):.0f}" if len(df) else "—",
              border=True)

    for uyari in kritik_eksikler(personeller, izinliler):
        st.warning(uyari, icon="⚠️")

    if df.empty:
        st.info("Seçili dönemde sorun kaydı yok.")
        return

    sol, sag = st.columns(2)
    with sol:
        st.subheader("Vardiyalara göre sorun")
        st.bar_chart(
            df["vardiya"].value_counts().reindex(VARDIYALAR, fill_value=0),
            x_label="Vardiya", y_label="Kayıt",
        )
    with sag:
        st.subheader("En sık kategoriler")
        st.bar_chart(df["kategori"].value_counts(), horizontal=True,
                     x_label="Kayıt", y_label="Kategori")
