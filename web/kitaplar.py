"""Kitaplar: liste, arama, akıllı arama, detay, ekleme, düzenleme, silme."""

from flask import Blueprint, abort, redirect, render_template, request, url_for

from services import kitap_servis, odunc_servis, oneri_servis
from web.ortak import db, islem

bp = Blueprint("kitaplar", __name__, url_prefix="/kitaplar")

FORM_ALANLARI = ("baslik", "yazar", "tur", "yil", "isbn", "aciklama")


def kitap_gecikmeleri(baglanti):
    """{kitap_id: en uzun gecikme günü}: liste sayfasında satır başına sorgu atmamak için."""
    sonuc = {}
    for kayit in odunc_servis.geciken_oduncler(baglanti):
        gun = odunc_servis.gecikme_gunu(kayit)
        sonuc[kayit["kitap_id"]] = max(gun, sonuc.get(kayit["kitap_id"], 0))
    return sonuc


@bp.route("")
def liste():
    b = db()
    sorgu = request.args.get("q", "").strip()
    akilli = request.args.get("akilli") == "1"

    akilli_sonuclar = None
    if sorgu and akilli:
        akilli_sonuclar, _ = islem(oneri_servis.akilli_ara, b, sorgu, limit=10)
        akilli_sonuclar = akilli_sonuclar or []
        kitaplar = []
    elif sorgu:
        kitaplar = kitap_servis.kitap_ara(b, sorgu)
    else:
        kitaplar = kitap_servis.kitaplari_listele(b)

    return render_template(
        "kitaplar.html",
        kitaplar=kitaplar,
        akilli_sonuclar=akilli_sonuclar,
        sorgu=sorgu,
        akilli=akilli,
        gecikmeler=kitap_gecikmeleri(b),
        toplam=len(kitap_servis.kitaplari_listele(b)),
    )


@bp.route("/<int:kitap_id>")
def detay(kitap_id):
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
        uyari = {"gun": gun, "ceza": gun * odunc_servis.GUNLUK_CEZA}

    return render_template(
        "kitap_detay.html",
        kitap=kitap,
        gecmis=gecmis,
        uyari=uyari,
        benzerler=oneri_servis.benzer_kitaplar(b, kitap_id, limit=5),
    )


@bp.route("/yeni", methods=["GET", "POST"])
def yeni():
    degerler = {alan: request.form.get(alan, "") for alan in FORM_ALANLARI}
    degerler["adet"] = request.form.get("adet", "1")
    if request.method == "POST":
        kitap_id, tamam = islem(
            kitap_servis.kitap_ekle, db(),
            degerler["baslik"], degerler["yazar"], tur=degerler["tur"], yil=degerler["yil"],
            aciklama=degerler["aciklama"], adet=degerler["adet"], isbn=degerler["isbn"],
            basari=f"'{degerler['baslik'].strip()}' eklendi.",
        )
        if tamam:
            return redirect(url_for("kitaplar.detay", kitap_id=kitap_id))
    return render_template("kitap_form.html", degerler=degerler, kitap=None)


@bp.route("/<int:kitap_id>/duzenle", methods=["GET", "POST"])
def duzenle(kitap_id):
    b = db()
    kitap = kitap_servis.kitap_getir(b, kitap_id)
    if kitap is None:
        abort(404)

    if request.method == "POST":
        degerler = {alan: request.form.get(alan, "") for alan in FORM_ALANLARI}
        degerler["adet"] = request.form.get("adet", "")
        _, tamam = islem(
            kitap_servis.kitap_guncelle, b, kitap_id,
            baslik=degerler["baslik"], yazar=degerler["yazar"], tur=degerler["tur"],
            yil=degerler["yil"], isbn=degerler["isbn"], aciklama=degerler["aciklama"],
            toplam_adet=degerler["adet"],
            basari="Kitap bilgileri güncellendi.",
        )
        if tamam:
            return redirect(url_for("kitaplar.detay", kitap_id=kitap_id))
    else:
        degerler = {alan: kitap[alan] if kitap[alan] is not None else "" for alan in FORM_ALANLARI}
        degerler["adet"] = kitap["toplam_adet"]
    return render_template("kitap_form.html", degerler=degerler, kitap=kitap)


@bp.route("/<int:kitap_id>/sil", methods=["POST"])
def sil(kitap_id):
    b = db()
    kitap = kitap_servis.kitap_getir(b, kitap_id)
    if kitap is None:
        abort(404)
    _, tamam = islem(kitap_servis.kitap_sil, b, kitap_id, basari=f"'{kitap['baslik']}' silindi.")
    if tamam:
        return redirect(url_for("kitaplar.liste"))
    return redirect(url_for("kitaplar.detay", kitap_id=kitap_id))
