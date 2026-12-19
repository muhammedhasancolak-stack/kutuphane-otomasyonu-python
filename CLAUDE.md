# CLAUDE.md: Kütüphane Otomasyonu (Python)

Bu dosya, Claude Code ile bu projede çalışırken bağlamı korumak içindir. Yeni bir
oturum açıldığında önce burası okunur. Her aşama bitince "Güncel durum" bölümünü güncelle.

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
| 4. Raporlar ve istatistikler | **Sıradaki** |
| 5. Yapay zeka: kitap öneri sistemi | Yapılmadı |
| 6. Tkinter arayüzü | Yapılmadı |
| 7. Son düzenlemeler, demo videosu, dokümantasyon | Yapılmadı |

Testler: 55 test, hepsi geçiyor (`python -m pytest -q`).

### Sıradaki aşamalar için notlar

- **4. Raporlar** (`services/rapor_servis.py`): en çok okunan kitaplar, en çok okunan
  türler, en aktif üyeler, gecikmedeki kitaplar (`odunc_servis.geciken_oduncler`
  hazır), toplam ceza. Plandaki "popülerlik analizi" de burada karşılanabilir.
- **5. Öneri sistemi** (`services/oneri_servis.py`): scikit-learn ile TF-IDF + kosinüs
  benzerliği. Metin olarak `baslik + yazar + tur + aciklama` kullan. Üyenin okuduğu
  kitaplara benzeyenleri öner, okuduklarını ve elindekileri çıkar. Hiç kaydı olmayan
  üye için (örnek veride Emre Yıldız) en popüler kitapları öner. Plandaki "akıllı arama"
  da aynı vektörlerle yapılabilir (sorguyu vektöre çevirip benzerlik).
- **6. Arayüz** (`ui/`): Tkinter, sekmeli (Kitaplar, Üyeler, Ödünç/İade, Raporlar,
  Öneriler). Arayüz sadece servisleri çağırır; iş kuralı arayüze yazılmaz. Servislerin
  fırlattığı `ValueError` mesajı doğrudan `messagebox` ile gösterilir.
- **7.** `demo.py` ve README'yi yeni aşamalarla güncelle, yeni demo videosu çek.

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

## Git düzeni

- Her aşama ayrı bir dalda geliştirilip `main`e `--no-ff` ile birleştirilir
  (commit mesajı: `Merge: 3. aşama - ...`).
- README'deki özellik tablosu, iş kuralları, test sayısı ve yol haritası her aşamada
  güncellenir.
