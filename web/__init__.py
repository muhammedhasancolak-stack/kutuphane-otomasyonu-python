"""Web arayüzü (v2): Flask ile tarayıcıda çalışan kütüphane otomasyonu.

Bu katman sadece servisleri çağırır; iş kuralları services/ içindedir.
Sayfalar bölümlere (blueprint) ayrılmıştır: genel, kitaplar, uyeler, odunc, raporlar, oneriler.
Çalıştırma: python web_baslat.py  (tarayıcıda http://127.0.0.1:5050 açılır)
"""

import secrets
from datetime import date

from flask import Flask, abort, render_template, request, session

from database import DB_YOLU, baglanti_al, tablolari_olustur
from web.ortak import baglantiyi_kapat


def create_app(ayarlar=None):
    """Uygulamayı kurar. Testlerde ayarlar={"VERITABANI": <geçici dosya>, ...} verilir."""
    app = Flask(__name__)
    app.config.from_mapping(VERITABANI=str(DB_YOLU), CSRF_KONTROL=True, GIRIS_KONTROL=True)
    if ayarlar:
        app.config.from_mapping(ayarlar)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = _gizli_anahtar(app)

    # Tablolar yoksa oluştur (var olan veriye dokunmaz).
    b = baglanti_al(app.config["VERITABANI"])
    tablolari_olustur(b)
    b.close()

    app.teardown_appcontext(baglantiyi_kapat)
    _filtreleri_kaydet(app)
    _csrf_korumasi(app)

    from web import genel, giris, kitaplar, odunc, oneriler, raporlar, uyeler
    for bolum in (giris, genel, kitaplar, uyeler, odunc, raporlar, oneriler):
        app.register_blueprint(bolum.bp)

    # Giriş ve rol kontrolü (web/giris.py). Testlerde GIRIS_KONTROL=False verilirse
    # her istek yönetici yetkisiyle çalışır (sayfa testleri girişle uğraşmasın diye).
    @app.before_request
    def oturum_kontrolu():
        if app.config["GIRIS_KONTROL"]:
            return giris.giris_kontrolu()
        return None

    @app.context_processor
    def ortak_degiskenler():
        degiskenler = {"aktif_bolum": request.blueprint}
        if app.config["GIRIS_KONTROL"]:
            degiskenler.update(giris.sablon_degiskenleri())
        else:
            degiskenler.update({"hesap": None, "yonetici": True})
        return degiskenler

    @app.errorhandler(403)
    def yetkisiz(_hata):
        return render_template("bulunamadi.html", mesaj="Bu işlem için yetkiniz yok."), 403

    @app.errorhandler(404)
    def bulunamadi(_hata):
        return render_template("bulunamadi.html"), 404

    @app.errorhandler(400)
    def gecersiz_istek(_hata):
        return render_template("bulunamadi.html", mesaj="Form süresi dolmuş olabilir. Sayfayı yenileyip tekrar deneyin."), 400

    return app


def _gizli_anahtar(app):
    """Oturum çerezlerini imzalayan anahtar. Koda yazılmaz:
    ortam değişkeninden (KUTUPHANE_GIZLI_ANAHTAR) ya da git dışındaki instance/ klasöründen gelir."""
    import os

    if os.environ.get("KUTUPHANE_GIZLI_ANAHTAR"):
        return os.environ["KUTUPHANE_GIZLI_ANAHTAR"]
    os.makedirs(app.instance_path, exist_ok=True)
    dosya = os.path.join(app.instance_path, "gizli_anahtar.txt")
    if not os.path.exists(dosya):
        with open(dosya, "w", encoding="utf-8") as f:
            f.write(secrets.token_hex(32))
    with open(dosya, encoding="utf-8") as f:
        return f.read().strip()


def _csrf_korumasi(app):
    """Basit CSRF koruması: her formda oturuma bağlı gizli bir anahtar bulunur.
    Başka bir sitenin, kullanıcının adına form göndermesini engeller."""

    def csrf_anahtari():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(16)
        return session["csrf"]

    app.jinja_env.globals["csrf_anahtari"] = csrf_anahtari

    @app.before_request
    def csrf_kontrol():
        if request.method == "POST" and app.config["CSRF_KONTROL"]:
            gelen = request.form.get("csrf")
            if not gelen or gelen != session.get("csrf"):
                abort(400)


def _filtreleri_kaydet(app):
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
