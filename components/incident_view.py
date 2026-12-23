"""Sorun & Devir Teslim sekmesi."""
import streamlit as st

from components.common import basarili_ve_yenile, mesaj_goster, sayac
from database.connection import session_scope
from database.constants import (DURUM_ACIK, DURUM_COZULDU, HATLAR,
                                SORUN_KATEGORILERI, VARDIYALAR)
from logic.excel_io import excel_raporu
from logic.services import sorun_ekle, sorun_kapat
from logic.similarity import benzer_sorunlar
from logic.summary import ozet_metni, vardiya_verisi
from logic.tables import izin_df, sorun_df

TARIH = "DD.MM.YYYY"


def _oneri_kutusu(baslik, aciklama, kategori, sorunlar) -> None:
    oneriler = benzer_sorunlar(baslik, aciklama, sorunlar, kategori)
    if not oneriler:
        return
    with st.container(border=True):
        st.info("Geçmişte benzer bir sorun şu şekilde çözülmüştü:", icon="💡")
        for puan, s in oneriler:
            with st.expander(f"{s.baslik} | {s.tarih:%d.%m.%Y} | "
                             f"benzerlik %{puan * 100:.0f}",
                             expanded=s is oneriler[0][1]):
                st.caption("Kök neden")
                st.text(s.kok_neden or "Belirtilmemiş")
                st.caption("Çözüm")
                st.text(s.cozum)


def _yeni_kayit(personeller, sorunlar, bugun) -> None:
    kisiler = {p.id: p.ad_soyad for p in personeller if p.aktif}
    n = sayac("sorun")
    s1, s2, s3 = st.columns(3)
    tarih = s1.date_input("Tarih", bugun, max_value=bugun, format=TARIH,
                          key=f"s_tarih_{n}")
    vardiya = s2.selectbox("Vardiya", VARDIYALAR, key=f"s_vardiya_{n}")
    hat = s3.selectbox("Üretim hattı", HATLAR, key=f"s_hat_{n}")
    kategori = s1.selectbox("Kategori", SORUN_KATEGORILERI, key=f"s_kat_{n}")
    durus = s2.number_input("Duruş (dakika)", 0, 1440, 0, 5, key=f"s_dur_{n}")
    bildiren = s3.selectbox("Bildiren (isteğe bağlı)", list(kisiler),
                            index=None, format_func=kisiler.get,
                            key=f"s_bildiren_{n}")
    baslik = st.text_input("Başlık", max_chars=150, key=f"s_baslik_{n}")
    aciklama = st.text_area("Açıklama", key=f"s_aciklama_{n}")
    _oneri_kutusu(baslik, aciklama, kategori, sorunlar)
    kok = st.text_area("Kök neden", key=f"s_kok_{n}")
    cozum = st.text_area("Çözüm", key=f"s_cozum_{n}")
    durum = st.radio("Durum", (DURUM_ACIK, DURUM_COZULDU), horizontal=True,
                     key=f"s_durum_{n}")

    if st.button("💾 Sorunu Kaydet", type="primary"):
        if not baslik.strip():
            st.error("Başlık zorunludur.")
        elif durum == DURUM_COZULDU and not cozum.strip():
            st.error("Çözüldü durumundaki kayıtta çözüm yazılmalıdır.")
        else:
            with session_scope() as oturum:
                sorun_ekle(oturum, tarih=tarih, vardiya=vardiya,
                           uretim_hatti=hat, kategori=kategori,
                           baslik=baslik.strip(), aciklama=aciklama.strip(),
                           kok_neden=kok.strip(), cozum=cozum.strip(),
                           durum=durum, durus_dakika=int(durus),
                           bildiren_id=bildiren)
            basarili_ve_yenile("sorun", "Sorun kaydedildi.")


def _acik_kayit_kapat(sorunlar) -> None:
    acik = {s.id: s for s in sorunlar if s.durum == DURUM_ACIK}
    with st.expander(f"✅ Açık kaydı kapat ({len(acik)} açık)"):
        if not acik:
            st.write("Açık kayıt yok.")
            return
        n = sayac("sorun")
        sid = st.selectbox(
            "Kayıt", list(acik), key=f"kapat_{n}",
            format_func=lambda i: f"#{i} {acik[i].tarih:%d.%m} "
                                  f"{acik[i].uretim_hatti}: {acik[i].baslik}")
        kok = st.text_area("Kök neden", acik[sid].kok_neden, key=f"kk_{sid}_{n}")
        cozum = st.text_area("Çözüm", acik[sid].cozum, key=f"kc_{sid}_{n}")
        if st.button("Çözüldü olarak işaretle"):
            if not cozum.strip():
                st.error("Çözüm açıklaması zorunludur.")
                return
            with session_scope() as oturum:
                sorun_kapat(oturum, sid, kok.strip(), cozum.strip())
            basarili_ve_yenile("sorun", f"#{sid} kapatıldı.")


def _vardiya_ozeti(personeller, izinler, sorunlar, bugun) -> None:
    st.subheader("📋 Tek tıkla vardiya özeti")
    s1, s2 = st.columns(2)
    gun = s1.date_input("Özet tarihi", bugun, format=TARIH)
    vardiya = s2.selectbox("Özet vardiyası", VARDIYALAR)
    tur_goster = st.checkbox(
        "İzin türünü metne ekle",
        help="Rapor bilgisi sağlık verisidir; yalnızca yetkililerle paylaşın.")

    secim = (gun, vardiya, tur_goster)
    if st.button("Özeti Oluştur", type="primary"):
        st.session_state["ozet_secimi"] = secim
    # Seçim değişirse eski özet gizlenir
    if st.session_state.get("ozet_secimi") != secim:
        return

    metin = ozet_metni(gun, vardiya, personeller, izinler, sorunlar,
                       tur_goster)
    st.code(metin, language=None, wrap_lines=True)

    devamsiz, _, bu_vardiya, devreden = vardiya_verisi(
        gun, vardiya, personeller, izinler, sorunlar)
    devamsiz_df = izin_df([z for _, z in devamsiz], personeller, gun)
    if not tur_goster:
        devamsiz_df = devamsiz_df.drop(columns=["Tür", "Açıklama"])
    st.download_button(
        "⬇️ Vardiya Excel'i", excel_raporu({
            "Devamsızlık": devamsiz_df,
            "Sorunlar": sorun_df(bu_vardiya),
            "Devreden Açıklar": sorun_df(devreden)}),
        file_name=f"vardiya_{gun:%Y%m%d}_{vardiya}.xlsx", on_click="ignore")


def sorun_sekmesi(personeller, izinler, sorunlar, bugun, gun_sayisi) -> None:
    mesaj_goster("sorun")
    with st.container(border=True):
        st.subheader("Yeni sorun kaydı")
        _yeni_kayit(personeller, sorunlar, bugun)
    _acik_kayit_kapat(sorunlar)
    with st.container(border=True):
        _vardiya_ozeti(personeller, izinler, sorunlar, bugun)

    st.subheader("Sorun kayıtları")
    donem = [s for s in sorunlar if 0 <= (bugun - s.tarih).days < gun_sayisi]
    st.dataframe(
        sorun_df(donem), hide_index=True, width="stretch",
        column_config={"Tarih": st.column_config.DateColumn(format=TARIH)})
