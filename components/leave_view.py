"""İzin & Rapor sekmesi."""
from datetime import timedelta

import streamlit as st

from components.common import basarili_ve_yenile, mesaj_goster, sayac
from database.connection import session_scope
from database.constants import GUNLER, HATLAR, IZIN_TURLERI, VARDIYALAR
from logic.calendar_tr import izin_hesapla
from logic.conflicts import izin_cakismasi
from logic.services import izin_ekle
from logic.tables import izin_df

TARIH = "DD.MM.YYYY"


def _kucult(metin: str) -> str:
    """Türkçe İ/I harflerine uygun küçük harf dönüşümü."""
    return metin.replace("İ", "i").replace("I", "ı").lower()


def _kayit_formu(personeller, izinler, bugun) -> None:
    # st.form kullanılmıyor: form içinde değerler anlık yeniden hesaplanmaz
    kisiler = {p.id: p for p in personeller if p.aktif}
    n = sayac("izin")
    s1, s2 = st.columns(2)
    pid = s1.selectbox(
        "Personel", list(kisiler), index=None, placeholder="Personel seçin",
        format_func=lambda i: f"{kisiler[i].ad_soyad} ({kisiler[i].sicil_no})",
        key=f"izin_kisi_{n}")
    tur = s2.selectbox("Tür", IZIN_TURLERI, key=f"izin_tur_{n}")
    bas = s1.date_input("Başlangıç", bugun, format=TARIH, key=f"izin_bas_{n}")
    bit = s2.date_input("Bitiş (dahil)", bugun, format=TARIH,
                        key=f"izin_bit_{n}")
    not_ = st.text_input("Açıklama (isteğe bağlı)", key=f"izin_not_{n}",
                         max_chars=300)

    if pid is None:
        st.info("Hesaplama için personel seçin.")
        return
    if bit < bas or (bit - bas).days > 365:
        st.error("Bitiş, başlangıçtan önce veya bir yıldan uzun olamaz.")
        return

    kisi = kisiler[pid]
    hesap = izin_hesapla(bas, bit, kisi.hafta_tatili)
    k1, k2, k3 = st.columns(3)
    k1.metric("Net İzin Günü", f"{hesap.net_gun:g}", border=True)
    k2.metric("Takvim Günü", hesap.takvim_gun, border=True)
    k3.metric("İşe Dönüş", f"{hesap.ise_donus:%d.%m.%Y}", border=True)
    st.caption(f"Hafta tatili: {GUNLER[kisi.hafta_tatili]} | "
               f"{kisi.uretim_hatti} / {kisi.vardiya}")
    if hesap.tatiller:
        st.caption("Aralıktaki resmi tatiller: " + ", ".join(
            f"{g:%d.%m} {ad}" for g, ad in hesap.tatiller))
    if tur == "İstirahat Raporu":
        st.caption("Not: İstirahat raporu resmi süreçte takvim günüyle sayılır.")

    kesisen = any(z.personel_id == pid and z.baslangic <= bit
                  and z.bitis >= bas for z in izinler)
    if kesisen:
        st.error("Bu personelin seçilen tarihlerle çakışan bir izni var.")

    uyarilar = izin_cakismasi(personeller, izinler, pid, bas,
                              max(hesap.ise_donus, bit + timedelta(1)))
    for ilk, son, mesaj in uyarilar:
        st.warning(f"**{ilk:%d.%m.%Y} - {son:%d.%m.%Y}** | {mesaj}", icon="⚠️")
    onay = True
    if uyarilar:
        onay = st.checkbox("Kritik eksikliğe rağmen kaydet",
                           key=f"izin_onay_{n}_{pid}_{bas}_{bit}")

    if st.button("💾 İzni Kaydet", type="primary",
                 disabled=kesisen or not onay):
        try:
            with session_scope() as oturum:
                izin_ekle(oturum, personel_id=pid, tur=tur, baslangic=bas,
                          bitis=bit, takvim_gun=hesap.takvim_gun,
                          net_gun=hesap.net_gun, ise_donus=hesap.ise_donus,
                          aciklama=not_.strip())
        except ValueError as hata:
            st.error(str(hata))
        else:
            basarili_ve_yenile("izin", f"{kisi.ad_soyad} için izin kaydedildi.")


def _kayit_tablosu(personeller, izinler, bugun) -> None:
    st.subheader("İzin kayıtları")
    df = izin_df(izinler, personeller, bugun)
    s1, s2, s3 = st.columns(3)
    durum = s1.multiselect("Durum", ("Aktif", "Planlanan", "Geçmiş"),
                           default=["Aktif", "Planlanan"])
    turler = s2.multiselect("İzin türü", IZIN_TURLERI)
    ara = s3.text_input("Ad veya sicil ara")
    s4, s5 = st.columns(2)
    hatlar = s4.multiselect("Hat", HATLAR)
    vardiyalar = s5.multiselect("Vardiya", VARDIYALAR, key="izin_f_vardiya")

    # Boş filtre "hepsi" anlamına gelir
    for sutun, secim in (("Durum", durum), ("Tür", turler), ("Hat", hatlar),
                         ("Vardiya", vardiyalar)):
        if secim:
            df = df[df[sutun].isin(secim)]
    if ara.strip():
        aranan = _kucult(ara.strip())
        metinler = df["Ad Soyad"] + " " + df["Sicil No"]
        df = df[metinler.map(lambda m: aranan in _kucult(m)).astype(bool)]
    tarih = st.column_config.DateColumn(format=TARIH)
    st.caption(f"{len(df)} kayıt")
    st.dataframe(df, hide_index=True, width="stretch", column_config={
        "Başlangıç": tarih, "Bitiş": tarih, "İşe Dönüş": tarih})


def izin_sekmesi(personeller, izinler, bugun) -> None:
    mesaj_goster("izin")
    with st.container(border=True):
        st.subheader("Yeni izin / rapor")
        _kayit_formu(personeller, izinler, bugun)
    _kayit_tablosu(personeller, izinler, bugun)
