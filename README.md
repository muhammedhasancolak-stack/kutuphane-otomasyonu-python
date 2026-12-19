# 📚 Kütüphane Otomasyonu (Python)

**Yapay Zeka ile Kodlama** dersi kapsamında geliştirilen proje ödevidir. Kütüphane otomasyonu kitapları, üyeleri ve ödünç işlemlerini yönetir. Ayrıca üyelerin okuma geçmişine göre **yapay zeka destekli kitap önerisi** yapar.

Projenin iki arayüzü var. İkisi de aynı servis katmanını (iş kurallarını) kullanır:

| Sürüm | Arayüz | Nasıl açılır? |
|---|---|---|
| **v1** | Masaüstü uygulaması (Tkinter) | `python main.py` ya da masaüstündeki **Kütüphane Otomasyonu** kısayolu |
| **v2** | Web arayüzü (Flask), giriş ekranı ve rollerle | `python web_baslat.py` ya da masaüstündeki **Kütüphane Otomasyonu (Web)** kısayolu |

## 🎬 Demo videosu

**[docs/demo-asama-1-2.mp4](docs/demo-asama-1-2.mp4)** · 2 dakika (1. ve 2. aşamalar; v2 için yeni video hazırlanacak)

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
| Ceza ödeme takibi | Cezanın ödenip ödenmediği tutulur; ödenmemiş cezası olan üyeye kitap verilmez | ✅ |
| Raporlar | En çok okunan kitaplar, tür dağılımı, aktif üyeler, gecikmedekiler, cezalar, genel özet | ✅ |
| Kitap öneri sistemi (YZ) | Okunan kitaplara benzer kitapları önerir, nedenini açıklar (TF-IDF + kosinüs benzerliği) | ✅ |
| Akıllı arama (YZ) | "cinayet dedektif", "uzay yolculuğu" gibi konu ifadeleriyle arama | ✅ |
| Türkçe sıralama | Listeler Türk alfabesine göre sıralanır (Ç, C'den sonra; İ, I'dan sonra gelir) | ✅ |
| Giriş doğrulaması | Yıl, adet, telefon ve e-posta kontrol edilir; hatalı girişte anlaşılır Türkçe mesaj | ✅ |
| Masaüstü arayüz (v1) | Tkinter ile 5 sekmeli arayüz: Kitaplar, Üyeler, Ödünç/İade, Raporlar, Öneriler | ✅ |
| Web arayüzü (v2) | Tarayıcıda çalışan arayüz: genel bakış, kitaplar, üyeler, ödünç/iade, raporlar, öneriler | ✅ |
| Giriş ve roller (v2) | **Yönetici** her şeyi yönetir; **üye** kataloğa göz atar ve kendi hesabını görür | ✅ |

## 🛠️ Teknolojiler

| Teknoloji | Neden? |
|---|---|
| **Python** | Projenin dili |
| **SQLite** | Python'la birlikte gelen, kurulum gerektirmeyen ilişkisel veritabanı |
| **Tkinter** | Python'la birlikte gelen masaüstü arayüz kütüphanesi (v1) |
| **Flask** | Hafif web çatısı; web arayüzü, oturum ve şablonlar (v2) |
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
   - Masaüstüne üç kısayol koyar: **Kütüphane Otomasyonu** (v1, masaüstü), **Kütüphane Otomasyonu (Web)** (v2, tarayıcıda açılır) ve **Kütüphane Testleri**.

> Windows "Bilgisayarınız korundu" uyarısı gösterirse **Ek bilgi → Yine de çalıştır** deyin.
> Kurulumdan sonra proje klasörünü taşırsanız `Kur.bat`'ı tekrar çalıştırın.

**Web kısayolu nasıl çalışır?** Kısayol küçültülmüş bir konsol penceresinde sunucuyu başlatır ve tarayıcıda `http://127.0.0.1:5050` adresini açar. Sunucu yalnızca bu bilgisayardan erişilebilir. **Kapatmak için** görev çubuğundaki konsol penceresini kapatın. Kısayola tekrar tıklanırsa eski sunucu kapatılıp yenisi açılır; böylece her zaman kodun son hali çalışır.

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

# 4. Örnek veriyi yükle (40 kitap, 10 üye, 31 ödünç kaydı, 2 demo hesap)
python seed.py

# 5a. Web arayüzünü (v2) başlat: tarayıcıda açılır
python web_baslat.py

# 5b. ya da masaüstü uygulamasını (v1) başlat
python main.py
```

İsteğe bağlı komutlar:

```powershell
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

`seed.py` her çalıştırıldığında veritabanını sıfırlar ve örnek veriyi baştan yükler. Örnek verilerdeki kişiler uydurmadır. Tarihler bugüne göre hesaplanır; böylece gecikmiş kayıtlar her zaman gecikmiş görünür.

### 🔑 Demo hesaplar (v2 web arayüzü)

`seed.py` iki **demo** hesap oluşturur (tanımları: `seed.py` → `DEMO_HESAPLAR`):

| Rol | Kullanıcı adı | Şifre | Neler yapabilir? |
|---|---|---|---|
| Yönetici | `yonetici` | `yonetici123` | Bütün sayfalar: kitap/üye ekleme, düzenleme, silme, ödünç verme, iade, ceza tahsili, raporlar, öneriler |
| Üye | `ayse` | `ayse123` | Kataloğa göz atma ve kendi **Hesabım** sayfası: elindeki kitaplar, okuma geçmişi, ödenmemiş ceza, kişisel öneriler |

> Bunlar yalnızca deneme içindir. Uygulama internete açılacaksa bu hesapların şifreleri değiştirilmelidir (sağ üstteki **Şifre değiştir**). Parolalar veritabanında düz metin olarak değil, tek yönlü özet (hash) olarak saklanır.

## 🖥️ Ekran görüntüleri

> Görsellerdeki kitap, üye ve ödünç kayıtları örnek verilerdir.

### v2: Web arayüzü

**Giriş:** her kullanıcı kendi hesabıyla girer; rolüne göre menü değişir

![Giriş](docs/ekran-goruntuleri/web-00-giris.jpg)

**Genel bakış (yönetici):** özet şeridi, gecikmedeki kitaplar ve tahmini cezalar, en çok okunanlar

![Genel bakış](docs/ekran-goruntuleri/web-01-genel-bakis.jpg)

**Kitap detayı:** kitap bilgileri, eski kütüphane kartlarından esinlenen **ödünç kartı** (gecikme varsa altta uyarı şeridi) ve yapay zekanın bulduğu benzer kitaplar

![Kitap detayı](docs/ekran-goruntuleri/web-02-kitap-detay.jpg)

**Ödünç / İade:** üye ve kitap seçerek ödünç verme, üyelerdeki kitaplar, iade anında ceza hesabı

![Ödünç / İade](docs/ekran-goruntuleri/web-03-odunc-iade.jpg)

**Raporlar:** tarih aralığıyla süzülebilen özet, popüler kitaplar, tür dağılımı ve diğer raporlar

![Raporlar](docs/ekran-goruntuleri/web-04-raporlar.jpg)

**Öneriler (yapay zeka):** üyeye özel öneriler ve her önerinin nedeni; önerilen kitap tek tıkla ödünç verilebilir

![Öneriler](docs/ekran-goruntuleri/web-05-oneriler.jpg)

**Hesabım (üye):** üyenin elindeki kitaplar, okuma geçmişi ve ona özel öneriler

![Hesabım](docs/ekran-goruntuleri/web-06-hesabim.jpg)

### v1: Masaüstü uygulaması (Tkinter)

> Görüntüler Linux'ta alındı; Windows'ta yazı tipi farklı görünür.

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

## ☁️ Canlıya alma (isteğe bağlı)

Proje [Render](https://render.com)'da ücretsiz yayınlanmaya hazırdır (`render.yaml`, `wsgi.py`):

1. Render'da bir hesap açın ve GitHub hesabınızı bağlayın.
2. **New → Blueprint** deyip bu repoyu seçin. Render `render.yaml` dosyasını okur.
3. Sorulduğunda iki şifreyi girin: `KUTUPHANE_YONETICI_SIFRE` (yönetici) ve `KUTUPHANE_UYE_SIFRE` (demo üye). Böylece README'deki demo şifreler canlı sitede geçmez. Oturum anahtarını Render kendisi üretir.
4. Kurulum birkaç dakika sürer (scikit-learn büyük bir paket). Bittiğinde `https://...onrender.com` adresi verilir.

> **Bilmeniz gerekenler (ücretsiz plan):** Site bir süre kullanılmayınca uykuya geçer; ilk açılış 30-60 saniye sürebilir. Disk kalıcı değildir: sunucu yeniden başlayınca veriler örnek veriye döner. Gösterim için yeterlidir; kalıcı veri için ücretli disk ya da PostgreSQL gerekir.

## 📁 Proje yapısı

```
kutuphane-otomasyonu-python/
├── main.py                 # v1 masaüstü uygulamasını başlatır (python main.py)
├── web_baslat.py           # v2 web arayüzünü başlatır ve tarayıcıyı açar
├── wsgi.py, render.yaml    # Canlı sunucu (Render) için giriş noktası ve yapılandırma
├── yz_degerlendirme.py     # Akıllı aramanın isabetini ölçen değerlendirme betiği
├── kurulum/                # Windows: Kur.bat (tek tıkla kurulum + masaüstü kısayolları)
├── database.py             # SQLite bağlantısı, tablolar, eski veritabanı güncellemesi, Türkçe arama/sıralama
├── seed.py                 # Örnek veri ve demo hesaplar
├── demo.py                 # 1-2. aşamaları adım adım gösteren tanıtım betiği
├── services/               # İş kuralları (arayüzden bağımsız)
│   ├── dogrulama.py        # Ortak giriş kontrolleri (yıl, adet, telefon, boş metin)
│   ├── kitap_servis.py
│   ├── uye_servis.py
│   ├── odunc_servis.py     # Ödünç, iade, gecikme, ceza ve ceza ödeme
│   ├── rapor_servis.py     # Raporlar ve istatistikler (sadece okuma)
│   ├── oneri_servis.py     # Yapay zeka: öneri, benzer kitaplar, akıllı arama
│   └── hesap_servis.py     # Giriş hesapları, parola özeti, şifre değiştirme
├── ui/                     # v1: Tkinter arayüzü (sadece ekranlar)
├── web/                    # v2: Flask web arayüzü (sadece ekranlar)
│   ├── __init__.py         # Uygulama kurulumu, CSRF koruması, biçim filtreleri
│   ├── giris.py            # Giriş, çıkış, roller, Hesabım sayfası
│   ├── genel.py, kitaplar.py, uyeler.py, odunc.py, raporlar.py, oneriler.py
│   ├── templates/          # Sayfa şablonları (Jinja)
│   └── static/stil.css     # Tasarım: kahve ve krem tonları, renkler tek yerde değişken
├── tests/                  # pytest testleri (servisler, Tkinter ve web)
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
| **Arayüz** (`ui/` ve `web/`) | Sadece ekranlar. İş kuralı içermez; servislerin hata mesajlarını gösterir. İki arayüz de aynı servisleri kullanır |

### Veritabanı tabloları

| Tablo | Alanlar |
|---|---|
| `kitaplar` | id, isbn, baslik, yazar, tur, yil, aciklama, toplam_adet, mevcut_adet |
| `uyeler` | id, ad, soyad, telefon, eposta, kayit_tarihi |
| `odunc` | id, kitap_id, uye_id, verilis_tarihi, son_teslim, iade_tarihi, ceza, ceza_odendi |
| `kullanicilar` | id, kullanici_adi, sifre_hash, rol (yonetici / uye), uye_id, olusturma_tarihi |

Eski sürümle oluşturulmuş bir veritabanı açıldığında yeni sütun ve tablolar otomatik eklenir; mevcut veriler korunur.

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

### Akıllı arama ne kadar isabetli? (değerlendirme)

`python yz_degerlendirme.py` komutu akıllı aramayı **20 elle etiketlenmiş sorguyla** ölçer. Her sorgu için örnek verideki ilgili kitaplar önceden belirlenmiştir (ör. "cinayet dedektif" → 4 polisiye). Bu, bilgi erişimi sistemlerini değerlendirmenin standart yoludur.

| Ölçü | Anlamı | Sonuç |
|---|---|---|
| İsabet@3 | İlk 3 sonucun ne kadarı ilgili? | **0,90** |
| MRR | İlk ilgili kitap kaçıncı sırada? (1,00 = her sorguda ilk sırada) | **1,00** |
| Alakasız@5 | İlk 5 sonuçta ortalama kaç ilgisiz kitap var? | 1,70 |

**Denenen ama alınmayan iyileştirme:** En iyi sonucun türündeki kitaplara ek puan vermek ("sözde ilgililik geri beslemesi") ve çok düşük puanlı sonuçları kesmek denendi. Ayarların seçildiği 12 sorguda isabet 0,89'dan 0,94'e çıktı, ama ayar seçiminde **kullanılmayan** 8 sorguda 0,92'den 0,85'e düştü. Bu bir aşırı uyum (overfitting) belirtisi olduğu için değişiklik alınmadı.

**Bilinen sınırlama:** Arama kelime parçalarına dayandığı için anlamca uzak ama aynı kelimeyi içeren kitaplar da listeye girebiliyor (ör. "uzay yolculuğu" aramasında açıklamasında "yolculuğu" geçen *Simyacı*). İlk sonuç her sorguda doğru; sorun daha çok listenin alt sıralarında. `tests/test_yz_degerlendirme.py` bu isabetin altına düşülmesini engelleyen bir gerileme testidir.

## 📏 İş kuralları

- Kitabın başlığı ve yazarı boş bırakılamaz, adedi en az 1 olmalıdır. Yayın yılı boş bırakılabilir; doluysa 1 ile gelecek yıl arasında olmalıdır.
- Aynı ISBN ile ikinci bir kitap eklenemez.
- Üyenin adı ve soyadı boş bırakılamaz. E-posta adresi geçerli biçimde olmalı ve başka bir üyede kayıtlı olmamalıdır. Telefon boş bırakılabilir; doluysa 10-13 rakamdan oluşmalıdır.
- Formdan metin olarak gelen değerler ("1950", "2") doğru türe çevrilir; çevrilemiyorsa anlaşılır bir hata mesajı gösterilir.
- Kitabın toplam adedi değişince raftaki adet de otomatik olarak güncellenir. Toplam adet, o an üyelerde olan kopya sayısının altına düşürülemez.
- Ödünç geçmişi olan kitap ya da üye, eski kayıtlar bozulmasın diye silinemez. Giriş hesabı olan üye de silinemez.
- Veritabanı kısıtları sayesinde raftaki adet ne eksiye düşebilir ne de toplam adedi aşabilir.
- Ödünç süresi **14 gün**. Son teslim günü iade eden üye ceza ödemez.
- Gecikme cezası **günde 5 TL**, iade anında hesaplanıp kaydedilir. Yönetici cezayı üye sayfasından **tahsil edildi** olarak işaretler (v2'de "Tahsil et", v1'de Üyeler sekmesinde "Seçili kaydın cezasını tahsil et").
- Bir üye aynı anda en fazla **3 kitap** alabilir.
- Gecikmiş kitabı ya da **ödenmemiş cezası** olan üye yeni kitap alamaz.
- Rafta olmayan kitap ödünç verilemez. Aynı kitap iade edilmeden aynı üyeye tekrar verilemez.
- Bir kitap iki kez iade edilemez; iade tarihi veriliş tarihinden önce olamaz.

Kurallardaki sayılar `services/odunc_servis.py` dosyasının başında tek yerde tanımlıdır.

### Güvenlik (v2)

- Giriş yapmadan hiçbir sayfa açılmaz. Üye rolü, yönetici sayfalarını açamaz ve yazma işlemi yapamaz; üye, ödünç kartlarında başka üyelerin adlarını göremez.
- Parolalar tek yönlü özet (hash) olarak saklanır.
- Bütün formlar CSRF anahtarıyla korunur.
- Oturum anahtarı koda yazılmaz: `KUTUPHANE_GIZLI_ANAHTAR` ortam değişkeninden ya da git'e eklenmeyen `instance/` klasöründen gelir.

## 🧪 Testler

```powershell
python -m pytest -v
```

Servis testleri her seferinde RAM'de sıfırdan oluşturulan ayrı bir veritabanında (`:memory:`) çalışır. Web testleri geçici bir dosya veritabanı kullanır. Bu sayede testler ne birbirini ne de gerçek `kutuphane.db` dosyasını etkiler.

Şu an **223 test** bulunuyor. Kapsadıkları konular:
- Kitap ve üye ekleme, getirme, güncelleme ve silme
- Hatalı girişlerin reddedilmesi: boş alan, aynı ISBN, geçersiz ya da kayıtlı e-posta, hatalı yıl/adet/telefon, formdan gelen metin değerler
- Türkçe harf duyarsız arama ve Türk alfabesine göre sıralama
- Stok güncelleme kuralları, ödünç geçmişi olan kayıtların silinememesi
- Ödünç verme ve iade kuralları, ceza hesabı (son gün, gecikme), ceza ödeme ve ödenmemiş ceza engeli
- Eski şemalı bir veritabanının otomatik güncellenmesi
- Hesaplar: parola özeti, giriş doğrulama, şifre değiştirme, rol kuralları
- Raporların örnek veride doğru sonuç vermesi, tarih aralığı süzme, boş veritabanı
- Önerilerin okunan türe uygun olması, okunan kitabın tekrar önerilmemesi, yeni üye, akıllı aramada Türkçe ekler
- Tkinter arayüzü: sekmeler, form hataları, ödünç verme, gecikmeli iadede ceza mesajı (ekran olmayan ortamda bu 10 test atlanır)
- Web arayüzü: bütün sayfalar, formlar (başarı ve hata), ödünç/iade, ceza tahsili, CSRF koruması, giriş zorunluluğu, yönetici/üye yetkileri
- Akıllı aramanın isabeti (20 sorguluk değerlendirme kümesi) ve canlı sunucu açılışı (örnek veri, şifre değiştirme)

## 🗺️ Yol haritası

- [x] **0. Kurulum:** git, sanal ortam, bağımlılıklar
- [x] **1. Veritabanı:** tablolar, kısıtlar, örnek veri
- [x] **2. Kitap ve üye servisleri:** ekleme, arama, güncelleme, silme ve testleri
- [x] **3. Ödünç, iade ve gecikme cezası**
- [x] **4. Raporlar ve istatistikler**
- [x] **5. Yapay zeka:** kitap öneri sistemi ve akıllı arama (TF-IDF)
- [x] **6. Tkinter arayüzü (v1)**
- [x] **7. Web arayüzü (v2):** bütün sayfalar, giriş ve roller, ceza ödeme takibi, giriş doğrulaması
- [x] **8. Ek işler:** Tkinter'da ceza tahsili, akıllı arama değerlendirmesi, canlıya alma hazırlığı
- [ ] **9. Teslim:** yeni demo videosu, isteğe bağlı olarak Render'da yayınlama

## 👤 Geliştirici

[@muhammedhasancolak-stack](https://github.com/muhammedhasancolak-stack)
