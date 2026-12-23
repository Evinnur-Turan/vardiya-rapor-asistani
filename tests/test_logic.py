"""Çakışma, öneri, özet ve Excel/CSV testleri."""
from datetime import date
from io import BytesIO
from types import SimpleNamespace as NS

from openpyxl import load_workbook

from logic.conflicts import izin_cakismasi
from logic.excel_io import (csv_cikti, dosya_oku, excel_raporu,
                            personel_dogrula, sablon_olustur, sorun_dogrula)
from logic.similarity import benzer_sorunlar
from logic.summary import ozet_metni
from logic.tables import izin_df, personel_df, sorun_df

GUN = date(2026, 12, 23)


def kisi(i, kritik=True):
    return NS(id=i, ad_soyad=f"Kişi {i}", sicil_no=f"P{i}", gorev="Operatör",
              uretim_hatti="Hat-1 Montaj", vardiya="Sabah", hafta_tatili=6,
              kritik=kritik, aktif=True, ise_giris=GUN)


def sorun(i, baslik, cozum="Tambur hizalandı.", durum="Çözüldü", gun=GUN):
    return NS(id=i, tarih=gun, vardiya="Sabah", uretim_hatti="Hat-1 Montaj",
              kategori="Mekanik Arıza", baslik=baslik, aciklama="",
              kok_neden="Hizasızlık", cozum=cozum, durum=durum,
              durus_dakika=15)


def izin(pid, bas, donus):
    return NS(personel_id=pid, baslangic=bas, bitis=donus, ise_donus=donus,
              tur="İstirahat Raporu", takvim_gun=1, net_gun=1.0, aciklama="")


def test_cakisma_yalnizca_kesisen_gunleri_bildirir():
    ekip = [kisi(1), kisi(2), kisi(3, kritik=False)]
    mevcut = [izin(2, date(2026, 12, 24), date(2026, 12, 26))]
    sonuc = izin_cakismasi(ekip, mevcut, 1, GUN, date(2026, 12, 28))
    assert [(a, b) for a, b, _ in sonuc] == [
        (date(2026, 12, 24), date(2026, 12, 25))]
    assert izin_cakismasi(ekip, mevcut, 3, GUN, date(2026, 12, 28)) == []


def test_oneri_turkce_ekleri_yakalar():
    kayitlar = [sorun(1, "Konveyör bandı kayması"),
                sorun(2, "Koli stoğu tükendi", "Depodan sevk yapıldı.")]
    for yazilan in ("konveyör bant kayıyor", "KONVEYOR BANDI"):
        assert [s.id for _, s in benzer_sorunlar(yazilan, "", kayitlar)] == [1]
    assert benzer_sorunlar("yemekhane kapısı bozuk", "", kayitlar) == []
    assert benzer_sorunlar("", "", kayitlar) == []


def test_ozet_izin_turunu_varsayilan_gizler():
    metin = ozet_metni(GUN, "Sabah", [kisi(1)],
                       [izin(1, GUN, date(2026, 12, 25))],
                       [sorun(1, "Eski iş", "", "Açık", date(2026, 12, 22))])
    assert "Kişi 1" in metin and "İstirahat" not in metin
    assert "AÇIK KALANLAR" in metin


def test_excel_uc_sayfa_ve_formul_korumasi():
    veri = excel_raporu({
        "Personel": personel_df([kisi(1)]),
        "İzinler": izin_df([izin(1, GUN, GUN)], [kisi(1)], GUN),
        "Vardiya Sorunları": sorun_df([sorun(1, "=1+1")])})
    wb = load_workbook(BytesIO(veri))
    assert wb.sheetnames == ["Personel", "İzinler", "Vardiya Sorunları"]
    assert wb["Vardiya Sorunları"]["F2"].data_type == "s"
    assert b"'=1+1" in csv_cikti(sorun_df([sorun(1, "=1+1")]))


def test_bos_sablon_ve_csv_personel_yukleme():
    assert personel_dogrula(dosya_oku(sablon_olustur("Personel"), "a.xlsx"),
                            set())[1] == ["Dosyada veri satırı yok."]
    csv = ("sicil_no;ad_soyad;gorev;uretim_hatti;vardiya;hafta_tatili;kritik;"
           "ise_giris\nP9;Şule Ağır;Operatör;Hat-3 Pres;Gece;Pazar;Evet;"
           "01.02.2025\n").encode("cp1254")
    kayit, hata = personel_dogrula(dosya_oku(csv, "p.csv"), set())
    assert not hata and kayit[0]["ise_giris"] == date(2025, 2, 1)
    assert personel_dogrula(dosya_oku(csv, "p.csv"), {"P9"})[1]


def test_sorun_yukleme_mukerrer_ve_hatali_satir():
    csv = ("tarih,vardiya,uretim_hatti,kategori,baslik,durum,durus_dakika,cozum\n"
           "22.12.2026,Sabah,Hat-3 Pres,Kalite,Test,Çözüldü,10,Yapıldı\n"
           "22.12.2026,Sabah,Hat-3 Pres,Kalite,Test,Çözüldü,10,Yapıldı\n"
           "31.12.2026,Öğle,Hat-3 Pres,Kalite,X,Açık,abc,\n").encode()
    kayit, hata = sorun_dogrula(dosya_oku(csv, "s.csv"), {}, set(), GUN)
    assert len(kayit) == 1 and len(hata) == 2
