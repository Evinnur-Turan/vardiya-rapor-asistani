"""Gerçekçi sentetik demo verisi: 25 personel, 30 günlük kayıt, izinler."""
from __future__ import annotations

import random
from datetime import date, timedelta

from sqlalchemy import delete, func, select

from database.constants import (DURUM_ACIK, DURUM_COZULDU, HATLAR,
                                IZIN_TURLERI, VARDIYALAR)
from database.models import IzinKaydi, Personel, VardiyaSorunu
from logic.calendar_tr import bugun_tr, izin_hesapla

ISIMLER = (
    "Ahmet Yılmaz", "Mehmet Kaya", "Ayşe Demir", "Fatma Şahin", "Mustafa Çelik",
    "Emine Yıldız", "Ali Aydın", "Zeynep Özdemir", "Hüseyin Arslan",
    "Elif Doğan", "Hasan Kılıç", "Merve Aslan", "İbrahim Çetin", "Büşra Kara",
    "Osman Koç", "Esra Kurt", "Murat Özkan", "Gamze Şimşek", "Yusuf Polat",
    "Derya Güneş", "Emre Korkmaz", "Seda Erdoğan", "Burak Aksoy",
    "Özlem Tekin", "Kemal Uçar",
)

GOREVLER = ("Bakım Teknisyeni", "Hat Operatörü", "Kalite Kontrol Elemanı")

# (kategori, başlık, açıklama, kök neden, çözüm)
SORUNLAR = (
    ("Mekanik Arıza", "Konveyör bandı kayması",
     "Bant sağa kayarak kenar koruyucuya sürttü.",
     "Tahrik tamburu hizasının bozulması.",
     "Tambur hizalandı, bant gerginliği ayarlandı."),
    ("Mekanik Arıza", "Pres hidrolik yağ kaçağı",
     "Pres altında yağ birikintisi görüldü.",
     "Silindir keçesinin aşınması.", "Keçe değiştirildi, yağ seviyesi tamamlandı."),
    ("Elektrik/Otomasyon", "Sensör ürünü algılamıyor",
     "Fotoelektrik sensör aralıklı olarak sinyal vermedi.",
     "Merceğin tozlanması ve braketin gevşemesi.",
     "Mercek temizlendi, braket sabitlendi."),
    ("Elektrik/Otomasyon", "Motor sürücüsü aşırı akım hatası",
     "Sürücü aşırı akım koduyla durdu.", "Redüktörde mekanik sıkışma.",
     "Sıkışma giderildi, akım değerleri ölçülüp sürücü resetlendi."),
    ("Kalite", "Etiket yanlış konumda",
     "Ürün etiketleri tolerans dışında yapıştı.",
     "Etiketleme kafası ayarının kayması.",
     "Kafa yeniden ayarlandı, ilk 20 ürün kontrol edildi."),
    ("Malzeme Tedarik", "Koli stoğu tükendi",
     "Paketleme koli beklediği için durdu.",
     "Min-stok seviyesinin güncellenmemesi.",
     "Depodan acil sevk yapıldı, min-stok seviyesi yükseltildi."),
    ("İş Güvenliği", "Acil stop butonu takılı kaldı",
     "Buton basıldıktan sonra geri dönmedi.", "Buton mekanizmasında kirlenme.",
     "Hat kilitlendi, buton değiştirildi ve test edildi."),
    ("IT/Yazılım", "Barkod okuyucu bağlantı kopması",
     "El terminali sisteme veri gönderemedi.", "Zayıf kablosuz sinyal.",
     "Erişim noktasının yeri değiştirildi."),
)


def personel_uret(rng: random.Random, bugun: date) -> list[dict]:
    """Personeli 9 hat/vardiya grubuna dengeli dağıtır."""
    gruplar = [(h, v) for h in HATLAR for v in VARDIYALAR]
    kayitlar = []
    for i, ad in enumerate(ISIMLER):
        hat, vardiya = gruplar[i % len(gruplar)]
        sira = i // len(gruplar)  # grup içindeki sıra: 0, 1, 2
        kayitlar.append(dict(
            sicil_no=f"P{1001 + i}", ad_soyad=ad, gorev=GOREVLER[sira],
            uretim_hatti=hat, vardiya=vardiya,
            hafta_tatili=rng.choice((5, 6, 6, 6)),
            kritik=sira < 2,
            ise_giris=bugun - timedelta(days=rng.randint(120, 2500)),
        ))
    return kayitlar


def sorun_uret(rng: random.Random, bugun: date) -> list[dict]:
    """Son 30 güne (bugün dahil) vardiya başına 0-2 sorun üretir."""
    kayitlar = []
    for gun_once in range(29, -1, -1):
        for vardiya in VARDIYALAR:
            for _ in range(rng.choice((0, 1, 1, 2))):
                kategori, baslik, aciklama, neden, cozum = rng.choice(SORUNLAR)
                # Açık kayıtlar yalnızca son 3 günde kalsın
                acik = gun_once < 3 and rng.random() < 0.4
                kayitlar.append(dict(
                    tarih=bugun - timedelta(days=gun_once), vardiya=vardiya,
                    uretim_hatti=rng.choice(HATLAR), kategori=kategori,
                    baslik=baslik, aciklama=aciklama,
                    kok_neden="" if acik else neden,
                    cozum="" if acik else cozum,
                    durum=DURUM_ACIK if acik else DURUM_COZULDU,
                    durus_dakika=rng.randrange(5, 95, 5),
                ))
    return kayitlar


def izin_uret(rng: random.Random, bugun: date, personel: list[dict]) -> list[dict]:
    """Aktif, geçmiş ve planlanmış izinler üretir.

    İlk grubun iki kritik personeli (indeks 0 ve 9) bilerek aynı anda
    izinlidir; böylece çakışma uyarısı demoda görünür.
    """
    # (personel indeksi, başlangıç farkı, bitiş farkı)
    planlar = (
        (0, -2, 3), (9, -1, 2), (4, 0, 4), (13, -3, 1), (20, -1, 6),
        (2, -20, -16), (7, -12, -11), (15, 7, 11), (22, 14, 18),
    )
    kayitlar = []
    for indeks, bas, bit in planlar:
        baslangic = bugun + timedelta(days=bas)
        bitis = bugun + timedelta(days=bit)
        hesap = izin_hesapla(baslangic, bitis, personel[indeks]["hafta_tatili"])
        kayitlar.append(dict(
            indeks=indeks, tur=rng.choice(IZIN_TURLERI[:3]),
            baslangic=baslangic, bitis=bitis,
            takvim_gun=hesap.takvim_gun, net_gun=hesap.net_gun,
            ise_donus=hesap.ise_donus, aciklama="Demo kaydı",
        ))
    return kayitlar


def demo_verisi_yukle(oturum, sifirla: bool = False) -> bool:
    """Veritabanı boşsa (veya sifirla=True ise) demo verisini yazar.

    Dönüş: veri yazıldıysa True.
    """
    if sifirla:
        for model in (VardiyaSorunu, IzinKaydi, Personel):
            oturum.execute(delete(model))
    elif oturum.scalar(select(func.count()).select_from(Personel)):
        return False

    rng = random.Random(42)
    bugun = bugun_tr()
    veriler = personel_uret(rng, bugun)
    personeller = [Personel(**v) for v in veriler]
    oturum.add_all(personeller)
    oturum.flush()  # id değerleri oluşsun

    for izin in izin_uret(rng, bugun, veriler):
        indeks = izin.pop("indeks")
        oturum.add(IzinKaydi(personel_id=personeller[indeks].id, **izin))

    for sorun in sorun_uret(rng, bugun):
        ekip = [p for p in personeller if p.vardiya == sorun["vardiya"]]
        oturum.add(VardiyaSorunu(bildiren_id=rng.choice(ekip).id, **sorun))
    return True
