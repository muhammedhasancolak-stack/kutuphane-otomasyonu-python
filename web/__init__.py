"""Web arayüzü (v2): Flask ile tarayıcıda çalışan kütüphane otomasyonu.

Bu katman sadece servisleri çağırır; iş kuralları services/ içindedir.
Çalıştırma: python web_baslat.py  (tarayıcıda http://127.0.0.1:5050 açılır)
"""

from datetime import date

from flask import Flask, abort, g, render_template, request

from database import DB_YOLU, baglanti_al, tablolari_olustur
from services import kitap_servis, odunc_servis, oneri_servis, rapor_servis


def create_app(ayarlar=None):
    """Uygulamayı kurar. Testlerde ayarlar={"VERITABANI": <geçici dosya>} verilir."""
    app = Flask(__name__)
    app.config.from_mapping(VERITABANI=str(DB_YOLU))
    if ayarlar:
        app.config.from_mapping(ayarlar)

    # Tablolar yoksa oluştur (var olan veriye dokunmaz).
    b = baglanti_al(app.config["VERITABANI"])
    tablolari_olustur(b)
    b.close()

    # --- Veritabanı bağlantısı: her istek kendi bağlantısını açar, istek bitince kapanır ---
    def db():
        if "baglanti" not in g:
            g.baglanti = baglanti_al(app.config["VERITABANI"])
        return g.baglanti

    @app.teardown_appcontext
    def baglantiyi_kapat(_hata):
        baglanti = g.pop("baglanti", None)
        if baglanti is not None:
            baglanti.close()

    # --- Şablonlarda kullanılan biçimlendirme filtreleri ---
    @app.template_filter("tarih")
    def tarih_filtresi(deger):
        """'2026-12-03' → '03.12.2026'"""
        if not deger:
            return "—"
        return date.fromisoformat(str(deger)).strftime("%d.%m.%Y")

    @app.template_filter("kisa_tarih")
    def kisa_tarih_filtresi(deger):
        """'2026-12-03' → '03.12.26' (ödünç kartı için)"""
        if not deger:
            return "—"
        return date.fromisoformat(str(deger)).strftime("%d.%m.%y")

    @app.template_filter("para")
    def para_filtresi(deger):
        """1234.5 → '1.234,50 TL'"""
        metin = f"{float(deger or 0):,.2f}"
        return metin.replace(",", "X").replace(".", ",").replace("X", ".") + " TL"

    @app.context_processor
    def ortak_degiskenler():
        return {"aktif_sayfa": request.endpoint}

    # --- Sayfalar ---
    @app.route("/")
    def ana_sayfa():
        b = db()
        return render_template(
            "ana_sayfa.html",
            ozet=rapor_servis.genel_ozet(b),
            gecikenler=rapor_servis.gecikme_raporu(b),
            populer=rapor_servis.en_cok_okunan_kitaplar(b, limit=5),
        )

    @app.route("/kitaplar")
    def kitaplar():
        b = db()
        sorgu = request.args.get("q", "").strip()
        akilli = request.args.get("akilli") == "1"

        akilli_sonuclar = None
        if sorgu and akilli:
            akilli_sonuclar = oneri_servis.akilli_ara(b, sorgu, limit=10)
            liste = []
        elif sorgu:
            liste = kitap_servis.kitap_ara(b, sorgu)
        else:
            liste = kitap_servis.kitaplari_listele(b)

        return render_template(
            "kitaplar.html",
            kitaplar=liste,
            akilli_sonuclar=akilli_sonuclar,
            sorgu=sorgu,
            akilli=akilli,
            gecikmeler=_kitap_gecikmeleri(b),
            toplam=len(kitap_servis.kitaplari_listele(b)),
        )

    @app.route("/kitaplar/<int:kitap_id>")
    def kitap_detay(kitap_id):
        b = db()
        kitap = kitap_servis.kitap_getir(b, kitap_id)
        if kitap is None:
            abort(404)

        gecmis = odunc_servis.kitap_gecmisi(b, kitap_id)
        gecikenler = [k for k in gecmis
                      if k["iade_tarihi"] is None and odunc_servis.gecikme_gunu(k) > 0]
        uyari = None
        if gecikenler:
            gun = max(odunc_servis.gecikme_gunu(k) for k in gecikenler)
            uyari = {"gun": gun, "ceza": gun * odunc_servis.GUNLUK_CEZA, "adet": len(gecikenler)}

        return render_template(
            "kitap_detay.html",
            kitap=kitap,
            gecmis=gecmis,
            uyari=uyari,
            benzerler=oneri_servis.benzer_kitaplar(b, kitap_id, limit=5),
        )

    @app.errorhandler(404)
    def bulunamadi(_hata):
        return render_template("bulunamadi.html"), 404

    return app


def _kitap_gecikmeleri(baglanti):
    """{kitap_id: en uzun gecikme günü}: liste sayfasında satır başına sorgu atmamak için."""
    sonuc = {}
    for kayit in odunc_servis.geciken_oduncler(baglanti):
        gun = odunc_servis.gecikme_gunu(kayit)
        sonuc[kayit["kitap_id"]] = max(gun, sonuc.get(kayit["kitap_id"], 0))
    return sonuc
