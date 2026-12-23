"""Uygulama genelinde kullanılan sabit listeler (tek doğruluk kaynağı)."""

VARDIYALAR = ("Sabah", "Akşam", "Gece")
HATLAR = ("Hat-1 Montaj", "Hat-2 Paketleme", "Hat-3 Pres")
IZIN_TURLERI = ("Yıllık İzin", "İstirahat Raporu", "Mazeret İzni", "Ücretsiz İzin")
SORUN_KATEGORILERI = (
    "Mekanik Arıza",
    "Elektrik/Otomasyon",
    "Kalite",
    "Malzeme Tedarik",
    "İş Güvenliği",
    "IT/Yazılım",
)
DURUM_ACIK = "Açık"
DURUM_COZULDU = "Çözüldü"
# date.weekday() ile uyumlu: Pazartesi = 0
GUNLER = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
