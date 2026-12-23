"""WhatsApp / e-posta için standart vardiya devir teslim metni."""
from __future__ import annotations

from datetime import date

from database.constants import DURUM_ACIK


def vardiya_verisi(gun: date, vardiya: str, personeller, izinler, sorunlar):
    """Özet için (devamsızlar, hafta tatilindekiler, sorunlar, devreden açıklar)."""
    ekip = {p.id: p for p in personeller if p.aktif and p.vardiya == vardiya}
    devamsiz = [(ekip[z.personel_id], z) for z in izinler
                if z.personel_id in ekip and z.baslangic <= gun < z.ise_donus]
    izinli = {p.id for p, _ in devamsiz}
    tatilde = [p for p in ekip.values()
               if p.hafta_tatili == gun.weekday() and p.id not in izinli]
    bu_vardiya = [s for s in sorunlar
                  if s.tarih == gun and s.vardiya == vardiya]
    # Geçmiş günlerden açık kalan tüm işler devredilir
    devreden = [s for s in sorunlar if s.tarih < gun and s.durum == DURUM_ACIK]
    return devamsiz, tatilde, bu_vardiya, devreden


def ozet_metni(gun: date, vardiya: str, personeller, izinler, sorunlar,
               izin_turu_goster: bool = False) -> str:
    devamsiz, tatilde, bu_vardiya, devreden = vardiya_verisi(
        gun, vardiya, personeller, izinler, sorunlar)
    durus = sum(s.durus_dakika for s in bu_vardiya)
    acik = sum(s.durum == DURUM_ACIK for s in bu_vardiya)

    satir = [
        "*VARDİYA DEVİR TESLİM ÖZETİ*",
        f"Tarih: {gun:%d.%m.%Y} | Vardiya: {vardiya}",
        f"Kayıt: {len(bu_vardiya)} | Açık: {acik} | Toplam duruş: {durus} dk",
        "",
        f"*DEVAMSIZLIK ({len(devamsiz)})*",
    ]
    for p, z in devamsiz:
        tur = f"{z.tur}, " if izin_turu_goster else ""
        satir.append(f"- {p.ad_soyad} ({p.uretim_hatti}): "
                     f"{tur}işe dönüş {z.ise_donus:%d.%m.%Y}")
    if not devamsiz:
        satir.append("- Yok")
    if tatilde:
        satir.append("Hafta tatilinde: " + ", ".join(p.ad_soyad for p in tatilde))

    satir += ["", "*SORUNLAR*"]
    for i, s in enumerate(bu_vardiya, 1):
        satir.append(f"{i}. [{s.durum}] {s.uretim_hatti} - {s.baslik} "
                     f"({s.kategori}, {s.durus_dakika} dk)")
        for etiket, deger in (("Açıklama", s.aciklama),
                              ("Kök neden", s.kok_neden), ("Çözüm", s.cozum)):
            if deger.strip():
                satir.append(f"   {etiket}: {deger.strip()}")
    if not bu_vardiya:
        satir.append("- Kayıtlı sorun yok")

    if devreden:
        satir += ["", "*ÖNCEKİ GÜNLERDEN AÇIK KALANLAR*"]
        satir += [f"- {s.tarih:%d.%m} {s.vardiya} | {s.uretim_hatti}: {s.baslik}"
                  for s in devreden]
    return "\n".join(satir)
