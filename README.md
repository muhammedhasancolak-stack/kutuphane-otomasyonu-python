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
| Kitap öneri sistemi (YZ) | Okunan kitaplara benzer kitapları önerir, nedenini açıklar (TF-IDF + kosinüs benzerliği) | ✅ |
| Akıllı arama (YZ) | "cinayet dedektif", "uzay yolculuğu" gibi konu ifadeleriyle arama | ✅ |
| Masaüstü arayüz | Tkinter ile 5 sekmeli arayüz: Kitaplar, Üyeler, Ödünç/İade, Raporlar, Öneriler | ✅ |
| Türkçe sıralama | Listeler Türk alfabesine göre sıralanır (Ç, C'den sonra; İ, I'dan sonra gelir) | ✅ |

## 🛠️ Teknolojiler

| Teknoloji | Neden? |
|---|---|
| **Python** | Projenin dili |
| **SQLite** | Python'la birlikte gelen, kurulum gerektirmeyen ilişkisel veritabanı |
| **Tkinter** | Python'la birlikte gelen masaüstü arayüz kütüphanesi |
| **scikit-learn** | Öneri sistemi için TF-IDF ve kosinüs benzerliği |
| **pytest** | Otomatik testler |

## 🚀 Kurulum ve çalıştırma

### Windows'ta tek tıkla kurulum

1. GitHub sayfasında **Code → Download ZIP** ile projeyi indirin ve ZIP'i bir klasöre çıkarın (ör. `Belgeler`).
2. `kurulum` klasöründeki **`Kur.bat`** dosyasına çift tıklayın.
3. Betik şunları yapar:
   - Python 3.10+ arar; yoksa kurmayı önerir.
   - Sanal ortamı oluşturup paketleri yükler.
   - Testleri çalıştırır.
   - Masaüstüne iki kısayol koyar: **Kütüphane Otomasyonu** (uygulamayı açar) ve **Kütüphane Testleri** (testleri çalıştırır).

> Windows "Bilgisayarınız korundu" uyarısı gösterirse **Ek bilgi → Yine de çalıştır** deyin.
> Kurulumdan sonra proje klasörünü taşırsanız `Kur.bat`'ı tekrar çalıştırın.

### Elle kurulum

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

# 4. Uygulamayı başlat (veritabanı boşsa örnek veri yüklemeyi önerir)
python main.py
```

İsteğe bağlı komutlar:

```powershell
# Veritabanını sıfırla ve örnek verileri yeniden yükle
python seed.py

# 1-2. aşamaların tanıtım demosu (konsolda)
python demo.py

# Raporları ve yapay zeka önerilerini konsolda görüntüle
python -m services.rapor_servis
python -m services.oneri_servis
```

> `Activate.ps1` çalıştırılırken "betik çalıştırma devre dışı" hatası alınırsa önce şu komutu çalıştırın:
> `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass`
>
> macOS / Linux'ta sanal ortam `source venv/bin/activate` komutuyla etkinleştirilir.
> Tkinter Windows ve macOS'taki Python kurulumunda hazır gelir; Linux'ta gerekirse `sudo apt install python3-tk` ile kurulur.

`seed.py` her çalıştırıldığında veritabanını sıfırlar ve örnek veriyi baştan yükler: 40 kitap, 10 üye, 31 ödünç kaydı. Örnek verilerdeki kişiler uydurmadır.

## 🖥️ Ekran görüntüleri

> Görsellerdeki kitap, üye ve ödünç kayıtları örnek verilerdir. Görüntüler Linux'ta alındı; Windows'ta yazı tipi farklı görünür.

**Kitaplar:** normal ve yapay zeka destekli akıllı arama, ekleme/güncelleme/silme, seçili kitaba benzeyenler

![Kitaplar](docs/ekran-goruntuleri/01-kitaplar.png)

**Üyeler:** gecikmiş kitabı olan üyeler kırmızı, seçili üyenin ödünç geçmişi ve toplam cezası

![Üyeler](docs/ekran-goruntuleri/02-uyeler.png)

**Ödünç / İade:** üyenin durumu (elindeki kitaplar, gecikme uyarısı), gecikenler kırmızı, iade anında ceza hesabı

![Ödünç / İade](docs/ekran-goruntuleri/03-odunc-iade.png)

**Raporlar:** özet kartları ve tarih aralığıyla süzülebilen 6 rapor

![Raporlar](docs/ekran-goruntuleri/04-raporlar.png)

**Öneriler (yapay zeka):** üyeye özel öneriler ve her önerinin nedeni; önerilen kitap tek tıkla ödünç verilebilir

![Öneriler](docs/ekran-goruntuleri/05-oneriler.png)

## 📁 Proje yapısı

```
kutuphane-otomasyonu-python/
├── main.py                 # Uygulamayı başlatır (python main.py)
├── kurulum/                # Windows: Kur.bat (tek tıkla kurulum + masaüstü kısayolu)
├── database.py             # SQLite bağlantısı, tablolar, Türkçe arama ve sıralama
├── seed.py                 # Örnek veri (kitaplar, üyeler, ödünç kayıtları)
├── demo.py                 # Yapılanları adım adım gösteren tanıtım betiği
├── services/               # İş kuralları (arayüzden bağımsız)
│   ├── kitap_servis.py
│   ├── uye_servis.py
│   ├── odunc_servis.py     # Ödünç, iade, gecikme ve ceza
│   ├── rapor_servis.py     # Raporlar ve istatistikler (sadece okuma)
│   └── oneri_servis.py     # Yapay zeka: öneri, benzer kitaplar, akıllı arama
├── ui/                     # Tkinter arayüzü (sadece ekranlar)
│   ├── uygulama.py         # Ana pencere, sekmeler, tema
│   ├── ortak.py            # Tablo, form, hata mesajı gibi ortak parçalar
│   ├── kitaplar_sekmesi.py
│   ├── uyeler_sekmesi.py
│   ├── odunc_sekmesi.py
│   ├── raporlar_sekmesi.py
│   └── oneriler_sekmesi.py
├── tests/                  # pytest testleri
│   ├── conftest.py
│   ├── test_kitap_servis.py
│   ├── test_uye_servis.py
│   ├── test_odunc_servis.py
│   ├── test_rapor_servis.py
│   ├── test_oneri_servis.py
│   └── test_arayuz.py
├── docs/
│   ├── kutuphane-proje-plani.pdf   # Proje planı
│   ├── akis-diyagramlari.md        # Ödünç ve iade akışları
│   ├── veritabani-tasarimi.md      # Tablolar ve ilişkiler
│   ├── ekran-goruntuleri/          # README'deki görseller
│   └── demo-asama-1-2.mp4          # Demo videosu
├── requirements.txt
└── pytest.ini
```

Kod üç katmana ayrılmıştır:

| Katman | Görevi |
|---|---|
| **Veri** (`database.py`) | Veritabanına okuma ve yazma |
| **Servis** (`services/`) | İş kuralları: ekleme, arama, kontroller. Kural ihlalinde Türkçe mesajlı `ValueError` fırlatır |
| **Arayüz** (`ui/`) | Sadece ekranlar (Tkinter). İş kuralı içermez; servislerin hata mesajlarını gösterir |

### Veritabanı tabloları

| Tablo | Alanlar |
|---|---|
| `kitaplar` | id, isbn, baslik, yazar, tur, yil, aciklama, toplam_adet, mevcut_adet |
| `uyeler` | id, ad, soyad, telefon, eposta, kayit_tarihi |
| `odunc` | id, kitap_id, uye_id, verilis_tarihi, son_teslim, iade_tarihi, ceza |

## 🤖 Yapay zeka: öneri sistemi nasıl çalışır?

1. Her kitap için bir metin oluşturulur: **başlık + yazar + tür + açıklama**.
2. **TF-IDF** bu metinleri sayı vektörlerine çevirir. Bir kitapta sık geçen ama diğerlerinde az geçen ifadeler ("ejderha", "dedektif") yüksek ağırlık alır.
3. Metin kelimeler yerine **3-5 harflik parçalara** bölünür. Böylece Türkçe ekler sorun olmaz: "dedektif" araması, açıklamasında "dedektiflik" geçen kitabı da bulur.
4. İki kitap arasındaki **kosinüs benzerliği** 0 ile 1 arasında bir puandır; 1'e yaklaştıkça konuları benzer demektir.

| Özellik | Fonksiyon | Açıklama |
|---|---|---|
| Kişisel öneri | `kitap_oner` | Üyenin okuduğu kitapların ortalaması "okuma zevki" kabul edilir; buna en çok benzeyen, okumadığı kitaplar önerilir. Her önerinin nedeni yazılır: *"'Hobbit' okuduğunuz için"* |
| Yeni üye | `kitap_oner` | Hiç kitap almamış üyeye en çok okunan kitaplar önerilir (soğuk başlangıç sorunu) |
| Benzer kitaplar | `benzer_kitaplar` | "Bunu okuyan şunları da sever" |
| Akıllı arama | `akilli_ara` | Konu ifadesiyle arama; kelime birebir geçmese de benzer kitapları getirir |

Örnek veride Ayşe'ye (Türk romanı okuyor) *Huzur* ve *Tehlikeli Oyunlar*, Elif'e (fantastik) *Rüzgârın Adı*, Can'a (popüler bilim) *Bencil Gen* önerilir.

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

Şu an **103 test** bulunuyor. Kapsadıkları konular:
- Kitap ve üye ekleme, getirme, güncelleme ve silme
- Hatalı girişlerin reddedilmesi: boş alan, aynı ISBN, geçersiz ya da kayıtlı e-posta
- Türkçe harf duyarsız arama
- Stok güncelleme kuralları
- Ödünç geçmişi olan kayıtların silinememesi
- Ödünç verme ve iade kuralları, ceza hesabı (son gün, gecikme), gecikmiş ve aktif ödünç listeleri
- Raporların örnek veride doğru sonuç vermesi, tarih aralığı süzme, boş veritabanı
- Önerilerin okunan türe uygun olması, okunan kitabın tekrar önerilmemesi, yeni üye, akıllı aramada Türkçe ekler
- Türk alfabesine göre sıralama
- Arayüz: sekmeler, form hataları, ödünç verme, gecikmeli iadede ceza mesajı, öneriden ödünç verme (ekran olmayan ortamda bu 10 test atlanır)

## 🗺️ Yol haritası

- [x] **0. Kurulum:** git, sanal ortam, bağımlılıklar
- [x] **1. Veritabanı:** tablolar, kısıtlar, örnek veri
- [x] **2. Kitap ve üye servisleri:** ekleme, arama, güncelleme, silme ve testleri
- [x] **3. Ödünç, iade ve gecikme cezası**
- [x] **4. Raporlar ve istatistikler**
- [x] **5. Yapay zeka:** kitap öneri sistemi ve akıllı arama (TF-IDF)
- [x] **6. Tkinter arayüzü**
- [ ] **7. Son düzenlemeler ve dokümantasyon**

## 👤 Geliştirici

[@muhammedhasancolak-stack](https://github.com/muhammedhasancolak-stack)
