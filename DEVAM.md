# DEVAM.md: Nerede kaldık? (19 Aralık 2026)

> **Güncelleme (19 Aralık akşamı):** Aşağıdaki "web arayüzü" planı tamamlandı. Flask ile
> bütün sayfalar, giriş ekranı ve roller (yönetici / üye), ceza ödeme takibi, servis giriş
> doğrulaması ve Windows web kısayolu eklendi; 217 test geçiyor. Tasarım olarak Bootstrap
> yerine kendi CSS'imiz kullanıldı (kartotek + kurumsal karması, kahve/krem). Güncel durum
> için `CLAUDE.md` ve `README.md`'ye bakın. Bu dosya o günün öğleden sonraki halini anlatır.

Bu dosya, projeye yeni bir Claude Code oturumunda (ya da eski bir sohbette) devam
edebilmek için yazıldı. 19 Aralık 2026'daki oturumda yapılanları, alınan kararları ve
sıradaki işleri anlatır. Kalıcı proje kuralları `CLAUDE.md`'dedir; burası "hikâye ve plan".

> Yeni oturuma başlarken şunu yazmak yeterli:
> **"DEVAM.md ve CLAUDE.md'yi oku, kaldığımız yerden devam edelim."**

---

## 1. Başlangıçtaki karışıklık ve çözümü

GitHub'da kütüphane konulu 3 ayrı repo vardı. İncelemenin sonucu:

| Repo | Dil | Ders | Ne oldu? |
|---|---|---|---|
| `kutuphane-otomasyonu` | C#, WinForms, .NET 8, SQLite | Nesne Yönelimli Programlama | Bitmiş proje (2 Aralık). **Commit geçmişiyle birlikte** `Nesne-Y-nelimli-Programlama-1` reposuna `kutuphane_otomasyonu/` klasörü olarak eklendi; orijinal 2 Aralık tarihleri korundu. Ayrı repo da hâlâ duruyor. |
| `kutuphane-yonetim-sistemi` | Python | Yapay Zeka ile Programlama | Aynı ödevin yarım kalmış ikinci sürümü (9 Aralık). İçindeki ödünç/iade mantığı, proje planı PDF'i ve akış diyagramları **bu repoya taşındı**. Artık kullanılmıyor; **arşivlenmesi gerekiyor** (GitHub → Settings → Archive; henüz yapılmadı). |
| `kutuphane-otomasyonu-python` | Python | Yapay Zeka ile Programlama | **Asıl repo (bu repo).** Tüm geliştirme burada. |

İki Python reposu birbirinin kopyası değildi: aynı ödev aynı gün iki ayrı oturumda baştan
yazılmıştı (kod benzerliği %21-28; tablolar, klasör düzeni ve test aracı farklı).

## 2. Bu oturumda yapılanlar (hepsi `main` dalında, GitHub'a gönderildi)

| Aşama | İçerik | Testler |
|---|---|---|
| 3 | `services/odunc_servis.py`: ödünç verme, iade, gecikme, ceza (14 gün, günde 5 TL, en fazla 3 kitap, gecikmiş kitabı olan alamaz) | +22 |
| 4 | `services/rapor_servis.py`: en çok okunanlar, tür dağılımı, aktif üyeler, hiç okunmayanlar, gecikme ve ceza raporları, genel özet (tarih aralığıyla) | +13 |
| 5 | `services/oneri_servis.py`: yapay zeka (TF-IDF, 3-5 harflik parçalar + kosinüs benzerliği): kişisel öneri ve nedeni, benzer kitaplar, akıllı arama, yeni üyeye popüler kitaplar | +23 |
| 6 | `ui/` + `main.py`: 5 sekmeli Tkinter arayüzü; ayrıca Türk alfabesine göre sıralama (`COLLATE TURKCE`) | +12 |
| Kurulum | `kurulum/Kur.bat` + `kur.ps1`: Windows'ta tek tıkla kurulum, masaüstüne "Kütüphane Otomasyonu" ve "Kütüphane Testleri" kısayolları | - |

Toplam **103 test**, hepsi geçiyor (`python -m pytest -q`; 10 arayüz testi ekran yoksa atlanır).
Ekran görüntüleri: `docs/ekran-goruntuleri/`.

### Doğrulanmamış olanlar
- `Kur.bat` Linux'ta PowerShell ile uçtan uca denendi (Python bulma, venv, paketler, testler).
  **Masaüstü kısayolu oluşturma adımı Windows'ta henüz denenmedi.**
- Arayüz Linux'ta (sanal ekran) denendi; Windows'ta nasıl göründüğüne henüz bakılmadı.
- Oturum buluttaydı; kullanıcının bilgisayarına (DESKTOP-RNDAI8B) bağlanılamadı. Claude
  masaüstü uygulamasının güncellenmesi ve Ayarlar → Claude Code → Remote Control'den bulut
  oturumlarına izin verilmesi gerekebilir (kesin değil).

## 3. Kullanıcının geri bildirimi: arayüz eski görünüyor

Tkinter arayüzü çalışıyor ama görünümü eski ve "doğrudan kullanılabilecek" kadar modern
değil. Kullanıcının niyeti: **web arayüzü yapmak**, 2 tıklamayla tarayıcıda açılsın,
mümkünse **canlıya almak (deploy)**.

### İyi haber: altyapı buna hazır
Bütün iş kuralları `services/` katmanında ve arayüzden bağımsız. Web arayüzü bu
servisleri olduğu gibi çağırabilir; 93 servis testi aynen geçerli kalır. Sadece `ui/`
yerine yeni bir arayüz katmanı yazılır. Tkinter arayüzü istenirse kalabilir.

### Seçenekler

| Seçenek | Görünüm | Emek | Canlıya alma | Not |
|---|---|---|---|---|
| **A. Flask + Bootstrap 5** (Jinja şablonları, istenirse htmx) | Modern, gerçek web sitesi | Orta | Render / Railway / PythonAnywhere | **Önerilen.** Ders için anlaşılır, gerçek bir web uygulaması; servisler doğrudan kullanılır |
| B. FastAPI (REST API) + React/Vue | En modern, uygulama hissi | Yüksek | Backend Render, frontend Vercel/Netlify | Proje süresine göre ağır olabilir |
| C. Streamlit | Temiz, "veri paneli" görünümü | En az | Streamlit Community Cloud (GitHub'dan 2 tıkla) | En hızlısı; ama form/CRUD ekranları kısıtlı, "web sitesi" değil "panel" gibi durur |
| D. Tkinter'ı modernleştirmek (CustomTkinter / ttkbootstrap) | Daha modern masaüstü | Az | Yok (masaüstü) | Web istenmiyorsa en kısa yol |

**Öneri: A (Flask + Bootstrap).** Kullanıcı daha önce `Ev-Fiyati-Tahmini` projesini
Render'da yayınlamış; aynı yol burada da kullanılabilir.

### Web'e geçerken dikkat edilecekler
- **SQLite ve ücretsiz sunucular:** Render'ın ücretsiz planında disk kalıcı değildir; sunucu
  yeniden başlayınca `kutuphane.db` sıfırlanır. Demo için sorun değil: açılışta
  `seed.py` ile örnek veri yüklenir. Kalıcı veri gerekirse PostgreSQL (Render/Neon) ya da
  ücretli kalıcı disk düşünülmeli.
- **Tarihler:** Örnek veri tarihleri bugüne göre hesaplanıyor; her açılışta gecikmeler
  doğru görünür.
- **Güvenlik:** Canlıya alınırsa giriş (login) olmadan herkes kayıt ekleyip silebilir.
  Proje planındaki akış diyagramında bir "Giriş Yap" adımı var; en azından basit bir
  yönetici girişi (Flask-Login ya da tek şifre) eklenmeli.
- **Bağımlılıklar:** `requirements.txt`'e `flask` ve sunucu için `gunicorn` eklenir.
  scikit-learn birkaç yüz MB yer kaplar; ücretsiz planlarda kurulum biraz uzun sürebilir.
- **Testler:** Flask'ın `test_client` ile sayfa testleri yazılabilir; servis testleri aynen kalır.

### Önerilen web planı (taslak)
1. `web/` klasörü: `app.py` (Flask), `templates/` (Bootstrap 5), `static/`.
2. Sayfalar: Ana sayfa (özet kartları + gecikenler), Kitaplar (arama + akıllı arama +
   benzerler), Üyeler (geçmiş), Ödünç/İade, Raporlar (grafikler için Chart.js), Öneriler.
3. Basit yönetici girişi.
4. Flask `test_client` ile sayfa testleri.
5. Render'a deploy: `gunicorn web.app:app`, açılışta tablo oluşturma + örnek veri.
6. README'ye canlı link ve ekran görüntüleri.

## 4. Açık kalan işler

- [ ] **Web arayüzü** (yukarıdaki plan). Kullanıcının bir sonraki hedefi bu.
- [ ] **7. aşama:** `demo.py` sadece 1-2. aşamaları gösteriyor, güncellenmeli; son kontrol;
      demo videosu (kullanıcı çekecek, Claude senaryo hazırlayabilir).
- [ ] `Kur.bat`'ı Windows'ta deneyip masaüstü kısayolunu doğrulamak.
- [ ] `kutuphane-yonetim-sistemi` reposunu arşivlemek (kullanıcı GitHub'dan yapacak).
- [ ] Ayrı duran C# `kutuphane-otomasyonu` reposuna "Bu proje artık NYP reposunda" notu
      eklensin mi? (Kullanıcıya soruldu, cevap bekleniyor.)
- [ ] Hocanın teslim için belirli bir repo linki isteyip istemediği kullanıcı tarafından
      kontrol edilmeli.
