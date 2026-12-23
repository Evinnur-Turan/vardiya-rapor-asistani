"""Veri aktarımı: Excel/CSV indirme ve doğrulamalı yükleme."""
import pandas as pd
import streamlit as st

from components.common import basarili_ve_yenile, mesaj_goster, sayac
from database.connection import demo_modu, session_scope
from logic.excel_io import (csv_cikti, dosya_oku, personel_dogrula,
                            sablon_olustur, sorun_dogrula)
from logic.services import toplu_ekle
from logic.tables import izin_df, personel_df, sorun_df

AZAMI_BOYUT = 5 * 1024 * 1024  # 5 MB


def rapor_sayfalari(personeller, izinler, sorunlar, bugun) -> dict:
    return {
        "Personel": personel_df(personeller),
        "İzinler": izin_df(izinler, personeller, bugun),
        "Vardiya Sorunları": sorun_df(sorunlar),
    }


def _yukleme(personeller, sorunlar, bugun) -> None:
    st.subheader("⬆️ Toplu veri yükleme")
    tur = st.radio("Veri türü", ("Personel", "Sorun"), horizontal=True)
    st.download_button(
        f"{tur} şablonunu indir", sablon_olustur(tur),
        file_name=f"{tur.lower()}_sablonu.xlsx", on_click="ignore")
    dosya = st.file_uploader(
        "Doldurulmuş dosya (.xlsx veya .csv)", type=["xlsx", "csv"],
        key=f"yukle_{tur}_{sayac('yukleme')}")
    if dosya is None:
        return
    if dosya.size > AZAMI_BOYUT:
        st.error("Dosya 5 MB sınırını aşıyor.")
        return
    try:
        df = dosya_oku(dosya.getvalue(), dosya.name)
    except Exception:  # bozuk dosyada uygulama çökmesin
        st.error("Dosya okunamadı. Geçerli bir Excel veya CSV yükleyin.")
        return

    if tur == "Personel":
        kayitlar, hatalar = personel_dogrula(
            df, {p.sicil_no for p in personeller})
    else:
        kayitlar, hatalar = sorun_dogrula(
            df, {p.sicil_no: p.id for p in personeller},
            {(s.tarih, s.vardiya, s.uretim_hatti, s.baslik)
             for s in sorunlar}, bugun)

    if hatalar:
        st.error(f"{len(hatalar)} hata bulundu. Hiçbir kayıt eklenmedi.")
        st.dataframe(pd.DataFrame({"Hata": hatalar[:100]}), hide_index=True,
                     width="stretch")
        return
    st.success(f"{len(kayitlar)} kayıt doğrulandı.")
    st.dataframe(df.head(20).astype(str), hide_index=True, width="stretch")
    if st.button(f"{len(kayitlar)} kaydı veritabanına ekle", type="primary"):
        with session_scope() as oturum:
            toplu_ekle(oturum, tur, kayitlar)
        basarili_ve_yenile("yukleme", f"{len(kayitlar)} kayıt eklendi.")


def veri_sekmesi(personeller, izinler, sorunlar, bugun) -> None:
    mesaj_goster("yukleme")
    st.subheader("⬇️ CSV indirme")
    sayfalar = rapor_sayfalari(personeller, izinler, sorunlar, bugun)
    for sutun, (ad, df) in zip(st.columns(3), sayfalar.items()):
        sutun.download_button(
            ad, csv_cikti(df), file_name=f"{ad}.csv", mime="text/csv",
            on_click="ignore", width="stretch")
    st.divider()
    if demo_modu():
        st.caption("Demo modu: gerçek kişisel veri yüklemeyin.")
    _yukleme(personeller, sorunlar, bugun)
