"""Excel/CSV dışa aktarma, şablon üretme ve doğrulamalı içe aktarma."""
from __future__ import annotations

from datetime import date, datetime
from io import BytesIO

import pandas as pd
from openpyxl import Workbook
from openpyxl.cell.cell import ILLEGAL_CHARACTERS_RE
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from database.constants import (DURUM_ACIK, DURUM_COZULDU, GUNLER, HATLAR,
                                SORUN_KATEGORILERI, VARDIYALAR)

AZAMI_SATIR = 5000

SABLONLAR = {
    "Personel": ("sicil_no", "ad_soyad", "gorev", "uretim_hatti", "vardiya",
                 "hafta_tatili", "kritik", "ise_giris"),
    "Sorun": ("tarih", "vardiya", "uretim_hatti", "kategori", "baslik",
              "aciklama", "kok_neden", "cozum", "durum", "durus_dakika",
              "bildiren_sicil"),
}
LISTELER = {
    "vardiya": VARDIYALAR, "uretim_hatti": HATLAR,
    "kategori": SORUN_KATEGORILERI, "hafta_tatili": GUNLER,
    "kritik": ("Evet", "Hayır"), "durum": (DURUM_ACIK, DURUM_COZULDU),
}


# ---------------------------------------------------------------- Dışa aktarma
def _sayfa_yaz(ws, df: pd.DataFrame) -> None:
    ws.append(list(df.columns))
    for satir in df.itertuples(index=False):
        ws.append([ILLEGAL_CHARACTERS_RE.sub("", d) if isinstance(d, str) else d
                   for d in satir])
    for satir in ws.iter_rows(min_row=2):
        for hucre in satir:
            if isinstance(hucre.value, str):
                hucre.data_type = "s"  # "=..." metni formül olarak çalışmasın
            elif isinstance(hucre.value, date):
                hucre.number_format = "DD.MM.YYYY"
            hucre.alignment = Alignment(vertical="top", wrap_text=True)
    for i, sutun in enumerate(df.columns, 1):
        uzunluk = max([len(str(sutun))] + [len(str(d)) for d in df[sutun]])
        ws.column_dimensions[get_column_letter(i)].width = min(uzunluk + 3, 50)
    for hucre in ws[1]:
        hucre.font = Font(bold=True, color="FFFFFF")
        hucre.fill = PatternFill("solid", fgColor="1F6FEB")
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = ws.dimensions


def _kaydet(wb: Workbook) -> bytes:
    tampon = BytesIO()
    wb.save(tampon)
    return tampon.getvalue()


def excel_raporu(sayfalar: dict[str, pd.DataFrame]) -> bytes:
    wb = Workbook()
    wb.remove(wb.active)
    for ad, df in sayfalar.items():
        _sayfa_yaz(wb.create_sheet(ad), df)
    return _kaydet(wb)


def csv_cikti(df: pd.DataFrame) -> bytes:
    """Türkçe Excel'in doğrudan açtığı CSV (noktalı virgül, BOM'lu UTF-8)."""
    guvenli = df.map(lambda d: "'" + d if isinstance(d, str)
                     and d.startswith(("=", "+", "-", "@")) else d)
    return guvenli.to_csv(index=False, sep=";").encode("utf-8-sig")


def sablon_olustur(tur: str) -> bytes:
    basliklar = SABLONLAR[tur]
    wb = Workbook()
    ws = wb.active
    ws.title = "Veri"
    ws.append(list(basliklar))
    for i, ad in enumerate(basliklar, 1):
        harf = get_column_letter(i)
        ws.column_dimensions[harf].width = 20
        ws[f"{harf}1"].font = Font(bold=True)
        if ad in LISTELER:  # açılır liste
            dv = DataValidation(
                type="list", formula1=f'"{",".join(LISTELER[ad])}"',
                allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{harf}2:{harf}{AZAMI_SATIR + 1}")
    bilgi = wb.create_sheet("Açıklama")
    bilgi.append(["Sütun", "Kural"])
    for ad in basliklar:
        kural = ", ".join(LISTELER.get(ad, ()))
        if ad in ("tarih", "ise_giris"):
            kural = "GG.AA.YYYY"
        elif ad == "durus_dakika":
            kural = "0 veya pozitif tam sayı"
        elif ad in ("aciklama", "kok_neden", "bildiren_sicil"):
            kural = "İsteğe bağlı"
        elif ad == "cozum":
            kural = "Durum 'Çözüldü' ise zorunlu"
        bilgi.append([ad, kural or "Zorunlu metin"])
    bilgi.column_dimensions["A"].width = 18
    bilgi.column_dimensions["B"].width = 80
    return _kaydet(wb)


# ---------------------------------------------------------------- İçe aktarma
def dosya_oku(icerik: bytes, ad: str) -> pd.DataFrame:
    """Excel veya CSV dosyasını ham nesne tablosu olarak okur."""
    if ad.lower().endswith(".csv"):
        try:
            metin = icerik.decode("utf-8-sig")
        except UnicodeDecodeError:
            metin = icerik.decode("cp1254")  # Windows Türkçe
        ilk = metin.splitlines()[0] if metin.strip() else ""
        ayrac = ";" if ilk.count(";") >= ilk.count(",") else ","
        df = pd.read_csv(BytesIO(metin.encode()), sep=ayrac, dtype=str,
                         keep_default_na=False)
    else:
        with pd.ExcelFile(BytesIO(icerik), engine="openpyxl") as xls:
            sayfa = "Veri" if "Veri" in xls.sheet_names else 0
            df = xls.parse(sayfa, dtype=object)
    df.columns = [str(c).strip().lower() for c in df.columns]
    return df


def _metin(deger) -> str:
    if deger is None or (not isinstance(deger, str) and pd.isna(deger)):
        return ""
    if isinstance(deger, float) and deger.is_integer():
        deger = int(deger)
    return str(deger).strip()


def _tarih(deger) -> date:
    if isinstance(deger, datetime) and not pd.isna(deger):
        return deger.date()
    if isinstance(deger, date) and not pd.isna(deger):
        return deger
    for bicim in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(_metin(deger), bicim).date()
        except ValueError:
            continue
    raise ValueError("tarih GG.AA.YYYY biçiminde olmalı")


def _secim(deger, secenekler, alan: str) -> str:
    if _metin(deger) not in secenekler:
        raise ValueError(f"{alan} geçersiz: '{_metin(deger)}'")
    return _metin(deger)


def _zorunlu(satir, alan: str, azami: int) -> str:
    deger = _metin(satir.get(alan))
    if not deger:
        raise ValueError(f"{alan} boş olamaz")
    if len(deger) > azami:
        raise ValueError(f"{alan} en fazla {azami} karakter olabilir")
    return deger


def _dogrula(df: pd.DataFrame, tur: str, satir_cevir):
    """Ortak akış: sütun kontrolü, satır satır dönüştürme, hata toplama."""
    istege_bagli = {"aciklama", "kok_neden", "cozum", "bildiren_sicil"}
    eksik = [s for s in SABLONLAR[tur] if s not in df.columns
             and s not in istege_bagli]
    if eksik:
        return [], [f"Eksik sütun: {', '.join(eksik)}"]
    if len(df) > AZAMI_SATIR:
        return [], [f"En fazla {AZAMI_SATIR} satır yüklenebilir."]
    kayitlar, hatalar = [], []
    for no, satir in enumerate(df.to_dict("records"), start=2):
        if not any(_metin(d) for d in satir.values()):
            continue  # tamamen boş satır
        try:
            kayitlar.append(satir_cevir(satir))
        except ValueError as hata:
            hatalar.append(f"Satır {no}: {hata}")
    if not kayitlar and not hatalar:
        hatalar.append("Dosyada veri satırı yok.")
    return kayitlar, hatalar


def personel_dogrula(df: pd.DataFrame, mevcut_siciller: set[str]):
    gorulen = set(mevcut_siciller)

    def cevir(s):
        sicil = _zorunlu(s, "sicil_no", 20)
        if sicil in gorulen:
            raise ValueError(f"sicil_no zaten var: {sicil}")
        kayit = dict(
            sicil_no=sicil, ad_soyad=_zorunlu(s, "ad_soyad", 100),
            gorev=_zorunlu(s, "gorev", 60),
            uretim_hatti=_secim(s["uretim_hatti"], HATLAR, "uretim_hatti"),
            vardiya=_secim(s["vardiya"], VARDIYALAR, "vardiya"),
            hafta_tatili=GUNLER.index(
                _secim(s["hafta_tatili"], GUNLER, "hafta_tatili")),
            kritik=_secim(s["kritik"], ("Evet", "Hayır"), "kritik") == "Evet",
            ise_giris=_tarih(s["ise_giris"]))
        gorulen.add(sicil)
        return kayit

    return _dogrula(df, "Personel", cevir)


def sorun_dogrula(df: pd.DataFrame, sicil_id: dict[str, int],
                  mevcut: set[tuple], bugun: date):
    """`mevcut`: (tarih, vardiya, hat, başlık) anahtarları; mükerrer engellenir."""
    gorulen = set(mevcut)

    def cevir(s):
        tarih = _tarih(s["tarih"])
        if tarih > bugun:
            raise ValueError("tarih gelecekte olamaz")
        try:
            durus = float(_metin(s["durus_dakika"]))
        except ValueError:
            durus = -1
        if durus < 0 or not durus.is_integer():
            raise ValueError("durus_dakika 0 veya pozitif tam sayı olmalı")
        sicil = _metin(s.get("bildiren_sicil"))
        if sicil and sicil not in sicil_id:
            raise ValueError(f"bildiren_sicil bulunamadı: {sicil}")
        kayit = dict(
            tarih=tarih,
            vardiya=_secim(s["vardiya"], VARDIYALAR, "vardiya"),
            uretim_hatti=_secim(s["uretim_hatti"], HATLAR, "uretim_hatti"),
            kategori=_secim(s["kategori"], SORUN_KATEGORILERI, "kategori"),
            baslik=_zorunlu(s, "baslik", 150),
            aciklama=_metin(s.get("aciklama")),
            kok_neden=_metin(s.get("kok_neden")),
            cozum=_metin(s.get("cozum")),
            durum=_secim(s["durum"], (DURUM_ACIK, DURUM_COZULDU), "durum"),
            durus_dakika=int(durus), bildiren_id=sicil_id.get(sicil))
        if kayit["durum"] == DURUM_COZULDU and not kayit["cozum"]:
            raise ValueError("çözülen kayıtta cozum boş olamaz")
        anahtar = (tarih, kayit["vardiya"], kayit["uretim_hatti"],
                   kayit["baslik"])
        if anahtar in gorulen:
            raise ValueError("aynı kayıt zaten var (mükerrer)")
        gorulen.add(anahtar)
        return kayit

    return _dogrula(df, "Sorun", cevir)
