# CLAUDE.md: Kütüphane Otomasyonu (Python)

Bu dosya, Claude Code ile bu projede çalışırken bağlamı korumak içindir. Yeni bir
oturum açıldığında önce burası okunur. Her aşama bitince "Güncel durum" bölümünü güncelle.

> **Önce `DEVAM.md`'yi oku:** son oturumda yapılanlar, kullanıcının geri bildirimi
> (arayüz eski görünüyor → web arayüzü ve canlıya alma planı) ve açık işler orada.

## Proje ne?

- **Ders:** Yapay Zeka ile Programlama (Python), proje ödevi.
- **Konu:** Kitap, üye ve ödünç işlemlerini yöneten, yapay zeka destekli kitap önerisi
  yapan bir kütüphane otomasyonu.
- **Asıl repo burası.** `kutuphane-yonetim-sistemi` reposu aynı ödevin eski, yarım
  kalmış ikinci sürümüdür. Oradaki ödünç/iade mantığı, proje planı ve akış diyagramları
  buraya taşındı; o repoda artık geliştirme yapılmayacak.
- C# / WinForms ile yapılan `kutuphane-otomasyonu` başka bir dersin (Nesne Yönelimli
  Programlama) ödevidir, bu projeyle ilgisi yoktur.
- Proje planı: `docs/kutuphane-proje-plani.pdf`. Akışlar: `docs/akis-diyagramlari.md`.
  Tablolar: `docs/veritabani-tasarimi.md`.

## Güncel durum

| Aşama | Durum |
|---|---|
| 0. Kurulum (git, venv, bağımlılıklar) | Bitti |
| 1. Veritabanı, kısıtlar, örnek veri (`seed.py`) | Bitti |
| 2. Kitap ve üye servisleri + testler | Bitti |
| 3. Ödünç, iade, gecikme cezası (`services/odunc_servis.py`) + testler | Bitti |
| 4. Raporlar ve istatistikler (`services/rapor_servis.py`) + testler | Bitti |
| 5. Yapay zeka: öneri, benzer kitaplar, akıllı arama (`services/oneri_servis.py`) + testler | Bitti |
| 6. Tkinter arayüzü (`ui/`, `main.py`) + arayüz testleri | Bitti |
| 7. Son düzenlemeler, demo videosu, dokümantasyon | Yapılmadı |
| Web arayüzü (Flask + Bootstrap önerildi) ve canlıya alma | **Sıradaki** (plan: `DEVAM.md`) |

Testler: 103 test, hepsi geçiyor (`python -m pytest -q`). 10'u arayüz testi; Tkinter ya da
ekran yoksa otomatik atlanır.
Uygulama: `python main.py` (veritabanı boşsa örnek veri yüklemeyi önerir).
Konsolda görmek için: `python seed.py`, ardından `python -m services.rapor_servis` ve
`python -m services.oneri_servis`.

### Sıradaki aşamalar için notlar

- **4. Raporlar (bitti):** `en_cok_okunan_kitaplar`, `tur_dagilimi`, `en_aktif_uyeler`,
  `hic_okunmayan_kitaplar`, `gecikme_raporu`, `ceza_raporu`, `genel_ozet`. Çoğu isteğe
  bağlı `baslangic`/`bitis` tarih aralığı alır. Plandaki "popülerlik analizi" bunlarla
  karşılandı. Öneri sistemi, yeni üyeye öneri için `en_cok_okunan_kitaplar` kullanabilir.
- **5. Öneri sistemi (bitti):** TF-IDF (`char_wb`, 3-5 harf, Türkçe eklere dayanıklı) +
  kosinüs benzerliği. `kitap_oner(b, uye_id, limit, sadece_raftakiler)`,
  `benzer_kitaplar(b, kitap_id)`, `akilli_ara(b, sorgu)`. Hepsi
  `{"id","baslik","yazar","tur","rafta","puan","neden"}` sözlükleri döndürür; `neden`
  arayüzde gösterilebilir. Geçmişi olmayan üyeye ve az benzer kitap varsa boş kalan
  yerlere popüler kitaplar gelir. Model her çağrıda güncel veriden kurulur.
- **6. Arayüz (bitti)** (`ui/`): Tkinter, sekmeli (Kitaplar, Üyeler, Ödünç/İade, Raporlar,
  Öneriler + akıllı arama kutusu). Arayüz sadece servisleri çağırır; iş kuralı arayüze yazılmaz. Servislerin
  fırlattığı `ValueError` mesajı doğrudan `messagebox` ile gösterilir.
- **7.** `demo.py` ve README'yi yeni aşamalarla güncelle, yeni demo videosu çek.

### Arayüz notları

- Her sekme `(ust, baglanti, durum)` alır ve bir `yenile()` metodu vardır; sekmeye her
  geçişte `yenile()` çağrılır, böylece bir sekmedeki değişiklik diğerlerinde görünür.
- Ortak parçalar `ui/ortak.py`: `Tablo` (Treeview), `Form`, `SecimKutusu` (yazdıkça
  süzülen açılır liste), `@guvenli` (ValueError'ı hata kutusunda gösterir),
  `tarih_goster` (GG.AA.YYYY), `para` (1.234,50 TL).
- Satır renkleri: `gecikme` (kırmızı), `uyari` (sarı), `soluk` (gri).
- Türkçe sıralama: SQL'de `ORDER BY baslik COLLATE TURKCE`, Python'da
  `sorted(..., key=database.tr_sirala_anahtari)`.
- Ekran görüntüleri `docs/ekran-goruntuleri/` altında (Linux'ta Xvfb ile alındı).
- Emoji kullanma: Windows'taki Tk 8.6 BMP dışı karakterleri her zaman gösteremiyor.

## Kod düzeni ve kurallar

- Katmanlar: `database.py` (veri) → `services/` (iş kuralları) → `ui/` (planlanıyor).
- Servis fonksiyonlarının ilk parametresi her zaman `baglanti`dır (sqlite3 bağlantısı).
- Kural ihlallerinde **Türkçe mesajlı `ValueError`** fırlatılır.
- Satırlar `sqlite3.Row`: alanlara `satir["baslik"]` şeklinde erişilir.
- Türkçe harf duyarsız arama için SQL içinde `tr_kucuk(...)` fonksiyonu kullanılır
  (`database.py`'de kayıtlı).
- Tarih alan fonksiyonlar `bugun=None` parametresi alır; testlerde sabit tarih verilir.
- Ödünç kuralları `services/odunc_servis.py` başında: 14 gün, günde 5 TL ceza,
  en fazla 3 kitap. `seed.py` de bu sabitleri kullanır.
- Kod, yorum, değişken ve commit mesajları **Türkçe**.
- Her yeni servis için `tests/` altına pytest testleri yaz. Testler `:memory:`
  veritabanı kullanır (`tests/conftest.py`: `bos_db`, `dolu_db`).
- `kutuphane.db` git'e eklenmez (`.gitignore`); `python seed.py` ile yeniden oluşur.

## Komutlar

```
python -m venv venv
.\venv\Scripts\Activate.ps1        (Windows)   |   source venv/bin/activate (macOS/Linux)
pip install -r requirements.txt
python seed.py                     # veritabanını sıfırla, örnek veriyi yükle
python demo.py                     # tanıtım demosu
python -m pytest -q                # testler
```

Windows'ta tek tıkla kurulum: `kurulum\Kur.bat` → `kurulum/kur.ps1` (Python bulur, venv +
paketler, testler, masaüstüne "Kütüphane Otomasyonu" ve "Kütüphane Testleri" kısayolları).
`kur.ps1` BOM'lu UTF-8 olmalı (Windows PowerShell 5.1 Türkçe karakterler için), `.bat`
dosyaları CRLF ve sadece ASCII (`.gitattributes`).

## Git düzeni

- Her aşama ayrı bir dalda geliştirilip `main`e `--no-ff` ile birleştirilir
  (commit mesajı: `Merge: 3. aşama - ...`).
- README'deki özellik tablosu, iş kuralları, test sayısı ve yol haritası her aşamada
  güncellenir.
