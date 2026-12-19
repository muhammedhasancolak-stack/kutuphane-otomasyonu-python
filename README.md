# 📚 Kütüphane Otomasyonu (Python)

**Yapay Zeka ile Kodlama** dersi kapsamında geliştirilen proje ödevidir. Kütüphane otomasyonu kitapları, üyeleri ve ödünç işlemlerini yönetir. Ayrıca üyelerin okuma geçmişine göre **yapay zeka destekli kitap önerisi** yapar.

> 🚧 Proje geliştirme aşamasındadır. Güncel durum için [Yol haritası](#-yol-haritası) bölümüne bakın.

## 🎬 Demo videosu

**[docs/demo-asama-1-2.mp4](docs/demo-asama-1-2.mp4)** · 2 dakika

Videoda şunlar gösteriliyor:
- Proje yapısı ve git geçmişi (her aşama ayrı bir dalda geliştirildi)
- Örnek verinin yüklenmesi: kitaplar, üyeler, gecikmedeki kitaplar, cezalı iadeler
- Kitap servisi: Türkçe harf duyarsız arama, ekleme, stok güncelleme ve kural hataları
- Üye servisi: ekleme, arama, e-posta kontrolleri ve silme kuralları

## ✨ Özellikler

| Özellik | Açıklama | Durum |
|---|---|---|
| Kitap yönetimi | Ekleme, listeleme, arama, güncelleme, silme | ✅ |
| Üye yönetimi | Ekleme, listeleme, arama, güncelleme, silme | ✅ |
| Türkçe arama | `İ/i`, `I/ı`, `Ü/ü` gibi harflerde büyük/küçük harf farkı gözetmez | ✅ |
| Ödünç verme ve iade | Stok takibi, teslim tarihi, gecikme kontrolü, kitap sınırı | ✅ |
| Gecikme cezası | Teslim tarihi geçince gün başına ceza hesabı | ✅ |
| Raporlar | En çok okunan kitaplar, tür dağılımı, aktif üyeler, gecikmedekiler, cezalar, genel özet | ✅ |
| Kitap öneri sistemi (YZ) | Okunan kitaplara benzer kitapları önerir (TF-IDF + kosinüs benzerliği) | ⬜ |
| Masaüstü arayüz | Tkinter ile sekmeli arayüz | ⬜ |

## 🛠️ Teknolojiler

| Teknoloji | Neden? |
|---|---|
| **Python** | Projenin dili |
| **SQLite** | Python'la birlikte gelen, kurulum gerektirmeyen ilişkisel veritabanı |
| **Tkinter** | Python'la birlikte gelen masaüstü arayüz kütüphanesi |
| **scikit-learn** | Öneri sistemi için TF-IDF ve kosinüs benzerliği |
| **pytest** | Otomatik testler |

## 🚀 Kurulum ve çalıştırma

Gereksinim: Python 3.10 veya üzeri.

```powershell
# 1. Projeyi indir
git clone https://github.com/muhammedhasancolak-stack/kutuphane-otomasyonu-python.git
cd kutuphane-otomasyonu-python

# 2. Sanal ortamı oluştur ve etkinleştir
python -m venv venv
.\venv\Scripts\Activate.ps1

# 3. Paketleri yükle
pip install -r requirements.txt

# 4. Veritabanını oluştur ve örnek verileri yükle
python seed.py

# 5. Tanıtım demosunu çalıştır
python demo.py

# 6. Raporları konsolda görüntüle
python -m services.rapor_servis
```

> `Activate.ps1` çalıştırılırken "betik çalıştırma devre dışı" hatası alınırsa önce şu komutu çalıştırın:
> `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`
>
> macOS / Linux'ta sanal ortam `source venv/bin/activate` komutuyla etkinleştirilir.

`seed.py` her çalıştırıldığında veritabanını sıfırlar ve örnek veriyi baştan yükler: 40 kitap, 10 üye, 31 ödünç kaydı. Örnek verilerdeki kişiler uydurmadır.

## 📁 Proje yapısı

```
kutuphane-otomasyonu-python/
├── database.py             # SQLite bağlantısı ve tabloların oluşturulması
├── seed.py                 # Örnek veri (kitaplar, üyeler, ödünç kayıtları)
├── demo.py                 # Yapılanları adım adım gösteren tanıtım betiği
├── services/               # İş kuralları (arayüzden bağımsız)
│   ├── kitap_servis.py
│   ├── uye_servis.py
│   ├── odunc_servis.py     # Ödünç, iade, gecikme ve ceza
│   └── rapor_servis.py     # Raporlar ve istatistikler (sadece okuma)
├── tests/                  # pytest testleri
│   ├── conftest.py
│   ├── test_kitap_servis.py
│   ├── test_uye_servis.py
│   ├── test_odunc_servis.py
│   └── test_rapor_servis.py
├── docs/
│   ├── kutuphane-proje-plani.pdf   # Proje planı
│   ├── akis-diyagramlari.md        # Ödünç ve iade akışları
│   ├── veritabani-tasarimi.md      # Tablolar ve ilişkiler
│   └── demo-asama-1-2.mp4          # Demo videosu
├── requirements.txt
└── pytest.ini
```

Kod üç katmana ayrılmıştır:

| Katman | Görevi |
|---|---|
| **Veri** (`database.py`) | Veritabanına okuma ve yazma |
| **Servis** (`services/`) | İş kuralları: ekleme, arama, kontroller. Kural ihlalinde Türkçe mesajlı `ValueError` fırlatır |
| **Arayüz** (`ui/`, planlanıyor) | Sadece ekranlar. Servis katmanına dokunmadan değiştirilebilir |

### Veritabanı tabloları

| Tablo | Alanlar |
|---|---|
| `kitaplar` | id, isbn, baslik, yazar, tur, yil, aciklama, toplam_adet, mevcut_adet |
| `uyeler` | id, ad, soyad, telefon, eposta, kayit_tarihi |
| `odunc` | id, kitap_id, uye_id, verilis_tarihi, son_teslim, iade_tarihi, ceza |

## 📏 İş kuralları

**Uygulananlar:**
- Kitabın başlığı ve yazarı boş bırakılamaz, adedi en az 1 olmalıdır.
- Aynı ISBN ile ikinci bir kitap eklenemez.
- Üyenin adı ve soyadı boş bırakılamaz. E-posta adresi geçerli biçimde olmalı ve başka bir üyede kayıtlı olmamalıdır.
- Kitabın toplam adedi değişince raftaki adet de otomatik olarak güncellenir. Toplam adet, o an üyelerde olan kopya sayısının altına düşürülemez.
- Ödünç geçmişi olan kitap ya da üye, eski kayıtlar bozulmasın diye silinemez.
- Veritabanı kısıtları sayesinde raftaki adet ne eksiye düşebilir ne de toplam adedi aşabilir.
- Ödünç süresi **14 gün**. Son teslim günü iade eden üye ceza ödemez.
- Gecikme cezası **günde 5 TL**, iade anında hesaplanıp kaydedilir.
- Bir üye aynı anda en fazla **3 kitap** alabilir.
- Gecikmiş kitabı olan üye yeni kitap alamaz.
- Rafta olmayan kitap ödünç verilemez. Aynı kitap iade edilmeden aynı üyeye tekrar verilemez.
- Bir kitap iki kez iade edilemez; iade tarihi veriliş tarihinden önce olamaz.

Kurallardaki sayılar `services/odunc_servis.py` dosyasının başında tek yerde tanımlıdır.

## 🧪 Testler

```powershell
python -m pytest -v
```

Testler her seferinde RAM'de sıfırdan oluşturulan ayrı bir veritabanında (`:memory:`) çalışır. Bu sayede ne birbirlerini ne de gerçek `kutuphane.db` dosyasını etkilerler.

Şu an **68 test** bulunuyor. Kapsadıkları konular:
- Kitap ve üye ekleme, getirme, güncelleme ve silme
- Hatalı girişlerin reddedilmesi: boş alan, aynı ISBN, geçersiz ya da kayıtlı e-posta
- Türkçe harf duyarsız arama
- Stok güncelleme kuralları
- Ödünç geçmişi olan kayıtların silinememesi
- Ödünç verme ve iade kuralları, ceza hesabı (son gün, gecikme), gecikmiş ve aktif ödünç listeleri
- Raporların örnek veride doğru sonuç vermesi, tarih aralığı süzme, boş veritabanı

## 🗺️ Yol haritası

- [x] **0. Kurulum:** git, sanal ortam, bağımlılıklar
- [x] **1. Veritabanı:** tablolar, kısıtlar, örnek veri
- [x] **2. Kitap ve üye servisleri:** ekleme, arama, güncelleme, silme ve testleri
- [x] **3. Ödünç, iade ve gecikme cezası**
- [x] **4. Raporlar ve istatistikler**
- [ ] **5. Yapay zeka:** kitap öneri sistemi (TF-IDF)
- [ ] **6. Tkinter arayüzü**
- [ ] **7. Son düzenlemeler ve dokümantasyon**

## 👤 Geliştirici

[@muhammedhasancolak-stack](https://github.com/muhammedhasancolak-stack)
