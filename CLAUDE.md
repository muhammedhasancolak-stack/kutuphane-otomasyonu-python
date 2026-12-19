# CLAUDE.md: Kütüphane Otomasyonu (Python)

Bu dosya, Claude Code ile bu projede çalışırken bağlamı korumak içindir. Yeni bir
oturum açıldığında önce burası okunur. Her aşama bitince "Güncel durum" bölümünü güncelle.

> **Geçmiş:** `DEVAM.md` 19 Aralık öğleden sonraki durumu ve web planının nasıl doğduğunu
> anlatır. Web arayüzü (v2) aynı akşam tamamlandı; güncel durum aşağıda.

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
| 7. Web arayüzü v2 (`web/`, `web_baslat.py`): tüm sayfalar, giriş/roller, ceza ödeme, doğrulama | Bitti |
| 8. Ek işler: Tkinter ceza tahsili, akıllı arama değerlendirmesi (`yz_degerlendirme.py`), canlıya alma hazırlığı (`wsgi.py`, `render.yaml`) | Bitti |
| 9. Yeni demo videosu (kullanıcı çekecek), isteğe bağlı Render'da yayınlama (kullanıcının hesabıyla) | **Sıradaki** |

Testler: 223 test, hepsi geçiyor (`python -m pytest -q`). 10'u Tkinter testi; Tkinter ya da
ekran yoksa otomatik atlanır.
Uygulama: v1 `python main.py` (Tkinter), v2 `python web_baslat.py` (Flask, 127.0.0.1:5050).
Demo hesaplar `seed.py` → `DEMO_HESAPLAR` (README'de belgeli).
Akıllı arama değerlendirmesi: `python yz_degerlendirme.py` (20 sorgu; P@3 0,90, MRR 1,00).
Tür geri beslemesi + göreli eşik denendi, ayrı sorgularda isabeti düşürdüğü için alınmadı.
Akıllı aramayı değiştirirsen bu betikle ölç; `tests/test_yz_degerlendirme.py` gerileme testi.
Kayıt/oluşturma tarihleri Python'da `date.today()` ile yazılır; SQLite `date('now')` UTC'dir.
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

### Web arayüzü notları (v2)

- Blueprint'ler: `genel`, `kitaplar`, `uyeler`, `odunc`, `raporlar`, `oneriler`, `giris`.
  Ortak yardımcılar `web/ortak.py`: `db()` (istek başına bağlantı), `islem()` (ValueError →
  flash "hata"), `donus()` (formdaki `donus` alanına yönlendirme).
- Giriş ve rol kontrolü tek yerde: `web/giris.py` → `giris_kontrolu`. Üyenin açabildiği
  sayfalar `UYE_SAYFALARI`; geri kalanı yönetici. Şablonlarda `yonetici` ve `hesap` değişkenleri.
- Her POST formunda `csrf` gizli alanı (`csrf_anahtari()`); `_durum.html` → `post_dugme` makrosu.
- Testlerde `create_app({"VERITABANI": tmp, "SECRET_KEY": ..., "CSRF_KONTROL": False,
  "GIRIS_KONTROL": False})`; giriş testleri `tests/test_giris.py`.
- Tasarım: `web/static/stil.css`, renkler başta değişken (kahve `--ana`, krem `--zemin`).
- Oturum anahtarı: `KUTUPHANE_GIZLI_ANAHTAR` ya da `instance/gizli_anahtar.txt` (git dışı).
- `web_baslat.py` eski sunucuyu (PID dosyası + portu dinleyen süreç) kapatıp yenisini açar.

### Tkinter arayüz notları (v1)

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

- Katmanlar: `database.py` (veri) → `services/` (iş kuralları) → `ui/` (v1 Tkinter) ve
  `web/` (v2 Flask). Arayüzler iş kuralı içermez.
- Servisler web formundan gelen metin değerleri kabul eder; dönüşüm ve kontrol
  `services/dogrulama.py` ile servis katmanında yapılır.
- Şema değişikliğinde `database._eski_semayi_guncelle` ile eski veritabanlarını göç ettir.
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
python web_baslat.py               # v2 web arayüzü
python main.py                     # v1 Tkinter
python demo.py                     # tanıtım demosu (1-2. aşama)
python -m pytest -q                # testler
```

Windows'ta tek tıkla kurulum: `kurulum\Kur.bat` → `kurulum/kur.ps1` (Python bulur, venv +
paketler, testler, masaüstüne "Kütüphane Otomasyonu", "Kütüphane Otomasyonu (Web)" ve
"Kütüphane Testleri" kısayolları).
`kur.ps1` BOM'lu UTF-8 olmalı (Windows PowerShell 5.1 Türkçe karakterler için), `.bat`
dosyaları CRLF ve sadece ASCII (`.gitattributes`).

## Git düzeni

- Her aşama ayrı bir dalda geliştirilip `main`e `--no-ff` ile birleştirilir
  (commit mesajı: `Merge: 3. aşama - ...`).
- README'deki özellik tablosu, iş kuralları, test sayısı ve yol haritası her aşamada
  güncellenir.
