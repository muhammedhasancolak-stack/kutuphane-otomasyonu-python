"""Giriş, çıkış ve rol kontrolü.

Roller (proje planı, "Kullanıcı rolleri"):
- yonetici: bütün sayfalar ve işlemler (ekleme, düzenleme, silme, ödünç, iade, ceza tahsili).
- uye: kataloğa göz atar, kendi hesabını (elindeki kitaplar, geçmiş, ceza, öneriler) görür.
Kontrol tek yerde (giris_kontrolu) yapılır; sayfa dosyalarına tek tek yazılmaz.
"""

from flask import (Blueprint, abort, flash, g, redirect, render_template, request,
                   session, url_for)

from services import hesap_servis, odunc_servis, oneri_servis, uye_servis
from web.ortak import db

bp = Blueprint("giris", __name__)

# Giriş yapmadan açılabilen sayfalar
ACIK_SAYFALAR = {"giris.giris", "static"}
# Üye rolünün açabildiği sayfalar (geri kalanlar sadece yönetici)
UYE_SAYFALARI = {"kitaplar.liste", "kitaplar.detay", "giris.hesabim", "giris.cikis",
                 "giris.sifre"}


def giris_kontrolu():
    """Her istekten önce çalışır: oturum yoksa giriş sayfasına, yetki yoksa hesap sayfasına."""
    g.hesap = None
    hesap_id = session.get("hesap_id")
    if hesap_id:
        g.hesap = hesap_servis.hesap_getir(db(), hesap_id)
        if g.hesap is None:            # hesap silinmiş: oturumu temizle
            session.pop("hesap_id", None)

    if request.endpoint in ACIK_SAYFALAR or request.endpoint is None:
        return None
    if g.hesap is None:
        return redirect(url_for("giris.giris", sonraki=request.full_path))
    if g.hesap["rol"] != "yonetici" and request.endpoint not in UYE_SAYFALARI:
        if request.method == "POST":
            abort(403)
        flash("Bu sayfa yalnızca yöneticiler içindir.", "hata")
        return redirect(url_for("giris.hesabim"))
    return None


def sablon_degiskenleri():
    hesap = getattr(g, "hesap", None)
    return {"hesap": hesap, "yonetici": bool(hesap and hesap["rol"] == "yonetici")}


@bp.route("/giris", methods=["GET", "POST"])
def giris():
    sonraki = request.values.get("sonraki", "")
    if request.method == "POST":
        hesap = hesap_servis.giris_dogrula(
            db(), request.form.get("kullanici_adi", "").strip(), request.form.get("sifre", "")
        )
        if hesap is None:
            flash("Kullanıcı adı ya da şifre hatalı.", "hata")
        else:
            session.clear()
            session["hesap_id"] = hesap["id"]
            if sonraki.startswith("/") and not sonraki.startswith("//"):
                return redirect(sonraki)
            hedef = "genel.ana_sayfa" if hesap["rol"] == "yonetici" else "giris.hesabim"
            return redirect(url_for(hedef))
    return render_template("giris.html", sonraki=sonraki,
                           kullanici_adi=request.form.get("kullanici_adi", ""))


@bp.route("/cikis", methods=["POST"])
def cikis():
    session.clear()
    flash("Çıkış yapıldı.", "basari")
    return redirect(url_for("giris.giris"))


@bp.route("/sifre", methods=["GET", "POST"])
def sifre():
    if request.method == "POST":
        try:
            if request.form.get("yeni") != request.form.get("yeni_tekrar"):
                raise ValueError("Yeni şifreler birbiriyle aynı değil.")
            hesap_servis.sifre_degistir(db(), g.hesap["id"], request.form.get("eski", ""),
                                        request.form.get("yeni", ""))
        except ValueError as hata:
            flash(str(hata), "hata")
        else:
            flash("Şifreniz değiştirildi.", "basari")
            return redirect(url_for("giris.hesabim"))
    return render_template("sifre.html")


@bp.route("/hesabim")
def hesabim():
    """Üyenin kendi sayfası. Yönetici hesabında üye bağlantısı yoksa genel bakışa yönlendirir."""
    b = db()
    uye_id = g.hesap["uye_id"]
    if not uye_id:
        return redirect(url_for("genel.ana_sayfa"))
    uye = uye_servis.uye_getir(b, uye_id)
    elindeki = odunc_servis.uyenin_elindeki_kitaplar(b, uye_id)
    return render_template(
        "hesabim.html",
        uye=uye,
        elindeki=[{"kayit": k, "gecikme": odunc_servis.gecikme_gunu(k)} for k in elindeki],
        gecmis=odunc_servis.uye_gecmisi(b, uye_id),
        odenmemis=odunc_servis.uyenin_odenmemis_cezasi(b, uye_id),
        oneriler=oneri_servis.kitap_oner(b, uye_id, limit=5),
        kurallar={"sure": odunc_servis.ODUNC_SURESI_GUN, "ceza": odunc_servis.GUNLUK_CEZA,
                  "maks": odunc_servis.MAKS_KITAP},
    )
