"""Üyeler: liste, arama, detay (elindeki kitaplar, geçmiş, öneriler), ekleme, düzenleme, silme."""

from flask import Blueprint, abort, redirect, render_template, request, url_for

from services import odunc_servis, oneri_servis, uye_servis
from web.ortak import db, islem

bp = Blueprint("uyeler", __name__, url_prefix="/uyeler")

FORM_ALANLARI = ("ad", "soyad", "telefon", "eposta")


def uye_ozetleri(baglanti):
    """{uye_id: {"elindeki": n, "gecikme": en uzun gecikme günü}}"""
    ozet = {}
    for kayit in odunc_servis.aktif_oduncler(baglanti):
        u = ozet.setdefault(kayit["uye_id"], {"elindeki": 0, "gecikme": 0})
        u["elindeki"] += 1
        u["gecikme"] = max(u["gecikme"], odunc_servis.gecikme_gunu(kayit))
    return ozet


@bp.route("")
def liste():
    b = db()
    sorgu = request.args.get("q", "").strip()
    uyeler = uye_servis.uye_ara(b, sorgu) if sorgu else uye_servis.uyeleri_listele(b)
    return render_template(
        "uyeler.html",
        uyeler=uyeler,
        sorgu=sorgu,
        ozetler=uye_ozetleri(b),
        toplam=len(uye_servis.uyeleri_listele(b)),
    )


@bp.route("/<int:uye_id>")
def detay(uye_id):
    b = db()
    uye = uye_servis.uye_getir(b, uye_id)
    if uye is None:
        abort(404)
    gecmis = odunc_servis.uye_gecmisi(b, uye_id)
    elindeki = odunc_servis.uyenin_elindeki_kitaplar(b, uye_id)
    return render_template(
        "uye_detay.html",
        uye=uye,
        elindeki=[{"kayit": k, "gecikme": odunc_servis.gecikme_gunu(k)} for k in elindeki],
        gecmis=gecmis,
        toplam_ceza=sum(k["ceza"] or 0 for k in gecmis),
        odenmemis=odunc_servis.uyenin_odenmemis_cezasi(b, uye_id),
        oneriler=oneri_servis.kitap_oner(b, uye_id, limit=5),
    )


@bp.route("/yeni", methods=["GET", "POST"])
def yeni():
    degerler = {alan: request.form.get(alan, "") for alan in FORM_ALANLARI}
    if request.method == "POST":
        uye_id, tamam = islem(
            uye_servis.uye_ekle, db(),
            degerler["ad"], degerler["soyad"], telefon=degerler["telefon"], eposta=degerler["eposta"],
            basari=f"{degerler['ad'].strip()} {degerler['soyad'].strip()} üye olarak eklendi.",
        )
        if tamam:
            return redirect(url_for("uyeler.detay", uye_id=uye_id))
    return render_template("uye_form.html", degerler=degerler, uye=None)


@bp.route("/<int:uye_id>/duzenle", methods=["GET", "POST"])
def duzenle(uye_id):
    b = db()
    uye = uye_servis.uye_getir(b, uye_id)
    if uye is None:
        abort(404)
    if request.method == "POST":
        degerler = {alan: request.form.get(alan, "") for alan in FORM_ALANLARI}
        _, tamam = islem(uye_servis.uye_guncelle, b, uye_id, **degerler,
                         basari="Üye bilgileri güncellendi.")
        if tamam:
            return redirect(url_for("uyeler.detay", uye_id=uye_id))
    else:
        degerler = {alan: uye[alan] or "" for alan in FORM_ALANLARI}
    return render_template("uye_form.html", degerler=degerler, uye=uye)


@bp.route("/<int:uye_id>/sil", methods=["POST"])
def sil(uye_id):
    b = db()
    uye = uye_servis.uye_getir(b, uye_id)
    if uye is None:
        abort(404)
    _, tamam = islem(uye_servis.uye_sil, b, uye_id, basari=f"{uye['ad']} {uye['soyad']} silindi.")
    if tamam:
        return redirect(url_for("uyeler.liste"))
    return redirect(url_for("uyeler.detay", uye_id=uye_id))
