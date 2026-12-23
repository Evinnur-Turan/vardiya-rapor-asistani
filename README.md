# 🏭 Vardiya Rapor Asistanı

Üretim sahasındaki **izin takibi, arıza kaydı ve vardiya devir teslimini** tek ekranda
toplayan Streamlit uygulaması. Portföy projesidir; tüm personel ve kayıtlar sentetiktir.

**Canlı demo:** `https://<uygulama-adi>.streamlit.app` (yayından sonra güncelleyin)

<!-- Ekran görüntülerini docs/ klasörüne koyup bu yorum satırlarını açın:
![Özet Panel](docs/ozet.png)
![Devir Teslim](docs/devir.png)
-->

## Amaç

Sahada izinler bir tabloda, arızalar defterde, devir teslim mesajlaşma grubunda tutulduğunda
bilgi dağılır. Bu proje üç soruya tek yerden yanıt verir:

- Bugün kim yok ve kritik bir pozisyon boşta mı?
- Bu arıza daha önce nasıl çözüldü?
- Sonraki vardiyaya ne devrediliyor?

## Özellikler

| Sekme | İçerik |
|---|---|
| 📊 Özet Panel | KPI kartları, vardiya ve kategori grafikleri, kritik personel uyarıları |
| 🗓️ İzin & Rapor | Anlık net gün ve işe dönüş hesabı, çakışma uyarısı, filtreli kayıtlar |
| 🔧 Sorun & Devir Teslim | Arıza kaydı ve kapatma, çözüm önerisi, devir teslim özeti |
| 📁 Veri Aktarımı | CSV indirme, Excel şablonu, doğrulamalı toplu yükleme |

Yan menüden çok sayfalı Excel raporu indirilebilir.

## Teknik mimari

**Kullanılanlar:** Python, Streamlit, SQLAlchemy 2.0, SQLite / PostgreSQL, pandas,
openpyxl, holidays, pytest.

```text
components/  Arayüz (Streamlit)
    │
logic/       İş kuralları, sorgular, servisler
    │
database/    ORM modelleri, bağlantı, demo verisi
```

Hesap, benzerlik, özet ve Excel modülleri arayüzden ayrıdır; sunucu açmadan test edilir.

### Veri modeli
`Personel 1─N IzinKaydi` ve `Personel 1─N VardiyaSorunu`. İzinli olma durumu ayrı bir
alan olarak tutulmaz, izin tarihlerinden hesaplanır.

### SQLAlchemy ve bağlantı
`DATABASE_URL` yoksa yerel SQLite, varsa PostgreSQL kullanılır; kod değişmez. Tablolar
ilk açılışta oluşturulur. Şema değişikliği için henüz migration aracı (Alembic) yoktur.

### Türkiye resmi tatil ve arefe motoru
- `holidays.Turkey` ile sabit resmi tatiller ve yıldan yıla kayan dini bayramlar tanınır.
  İleri tarihli dini bayramlar tahmini olabilir; resmi takvimden doğrulayın.
- Kişiye özel hafta tatili ve tam gün tatiller net izinden düşülmez.
- Arefe ve 28 Ekim (yarım gün) 0,5 gün sayılır. Bu bir tasarım kararıdır, şirket
  politikasına göre `logic/calendar_tr.py` içinden değiştirilebilir.
- İşe dönüş, izinden sonraki ilk çalışılan gündür.

### Veri minimizasyonu (KVKK gözetilerek)
Devir teslim metnine izin türü (örneğin istirahat raporu) **varsayılan olarak yazılmaz**;
kullanıcı bilinçli olarak işaretlemelidir. Bu tek başına KVKK uyumu sağlamaz: tam Excel
raporu ve izin tablosu izin türünü içerir. Gerçek veride yetkilendirme, aydınlatma,
saklama süresi ve erişim kaydı gerekir.

### Kelime benzerliğine dayalı çözüm önerisi
Metinler Türkçe İ/I kurallarıyla küçültülür, aksanlar sadeleştirilir, etkisiz kelimeler
atılır. Ek almış kelimeler ortak köke göre eşleşir ve çözülmüş kayıtlar puanlanır.
Yapay zekâ modeli değildir; eş anlamlıları yakalayamaz.

### Excel doğrulama
Şablonlar açılır listeler içerir. Yüklemede sütunlar, tarih biçimi, izinli değerler ve
mükerrer kayıtlar satır satır denetlenir; **tek hata varsa hiçbir satır yazılmaz**.
Dışa aktarımda formül enjeksiyonuna karşı metin hücreleri korunur.

## Klasör yapısı

```text
vardiya-rapor-asistani/
├── app.py
├── requirements.txt / requirements-dev.txt
├── conftest.py
├── .gitignore
├── .streamlit/          config.toml, secrets.toml.example
├── components/          login, sidebar, dashboard, leave_view,
│                        incident_view, data_view, common
├── database/            constants, models, connection, seed_data
├── logic/               auth, calendar_tr, conflicts, similarity, summary,
│                        tables, excel_io, queries, services
└── tests/               test_auth, test_calendar, test_logic
```

## Kurulum

Python 3.10 veya üzeri gerekir.

```bash
git clone https://github.com/<kullanici-adi>/vardiya-rapor-asistani.git
cd vardiya-rapor-asistani
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
pytest
streamlit run app.py
```

## Canlıya alma (Streamlit Community Cloud)

1. Proje dosyalarını GitHub deposunun **köküne** gönderin:
   ```bash
   git init
   git add .
   git status            # secrets.toml ve *.db listede OLMAMALI
   git commit -m "Vardiya Rapor Asistanı"
   git branch -M main
   git remote add origin https://github.com/<kullanici-adi>/vardiya-rapor-asistani.git
   git push -u origin main
   ```
2. [share.streamlit.io](https://share.streamlit.io) üzerinde GitHub ile giriş yapıp yeni
   uygulama oluşturun; dal `main`, ana dosya `app.py`.
3. **Advanced settings** içinden Python sürümünü (ör. 3.12) seçin. Sürüm sonradan ancak
   uygulama silinip yeniden kurularak değiştirilebilir.
4. Demo için Secrets alanını boş bırakmanız yeterlidir. Deploy'a basın.

Uygulama 12 saat ziyaret almazsa uykuya geçer; açan kişi bir düğmeyle uyandırır.
Görüşme öncesinde linki bir kez açın.

### Ayarlar

| Secret | Varsayılan | Açıklama |
|---|---|---|
| `DATABASE_URL` | yok (SQLite) | PostgreSQL / Supabase adresi |
| `DEMO_MODE` | SQLite'ta açık, harici DB'de kapalı | Demo girişi ve veri sıfırlama |
| `APP_PIN` | yok | Demo kapalıyken zorunlu |

SQLite dosyası bulutta kalıcı değildir; uygulama yeniden kurulduğunda demo verisi
baştan üretilebilir. Kalıcılık için Supabase **Session pooler** adresini kullanın
(doğrudan bağlantı adresi IPv6'dır). Demo verisinin tarihleri üretildiği güne göredir;
eskirse yan menüden **Örnek Demo Verisi Yükle** ile yenileyin.

## Sınırlamalar

- PIN, gerçek kimlik doğrulama değildir: kullanıcı bazlı hesap ve rol yoktur, deneme
  sınırı yalnızca tarayıcı oturumu içindir.
- Demo ortamı ortaktır; ziyaretçiler birbirinin eklediği kayıtları görür.
- İzin kaydı düzenleme ve silme henüz yoktur.
