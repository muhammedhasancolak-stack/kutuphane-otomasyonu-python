"""Web sayfalarının ortak yardımcıları: veritabanı bağlantısı, form işlemleri, yönlendirme."""

from flask import current_app, flash, g, redirect, request, url_for

from database import baglanti_al


def db():
    """Bu isteğe ait veritabanı bağlantısı (istek bitince kapanır, bkz. create_app)."""
    if "baglanti" not in g:
        g.baglanti = baglanti_al(current_app.config["VERITABANI"])
    return g.baglanti


def baglantiyi_kapat(_hata=None):
    baglanti = g.pop("baglanti", None)
    if baglanti is not None:
        baglanti.close()


def islem(fonksiyon, *args, basari=None, **kwargs):
    """Servis fonksiyonunu çağırır. Kural hatasını (ValueError) sayfada mesaj olarak gösterir.

    Başarılıysa (sonuç, True), hata varsa (None, False) döndürür.
    """
    try:
        sonuc = fonksiyon(*args, **kwargs)
    except ValueError as hata:
        flash(str(hata), "hata")
        return None, False
    if basari:
        flash(basari, "basari")
    return sonuc, True


def donus(varsayilan, **degerler):
    """Formdaki 'donus' adresine (sadece site içi) ya da varsayılan sayfaya yönlendirir."""
    hedef = request.form.get("donus") or request.args.get("donus")
    if hedef and hedef.startswith("/") and not hedef.startswith("//"):
        return redirect(hedef)
    return redirect(url_for(varsayilan, **degerler))


def tarih_param(ad):
    """URL'deki 'YYYY-MM-DD' tarihini döndürür; boş ya da hatalıysa None."""
    from datetime import date

    deger = request.args.get(ad, "").strip()
    if not deger:
        return None
    try:
        return date.fromisoformat(deger)
    except ValueError:
        flash(f"Geçersiz tarih: {deger}", "hata")
        return None
