"""Ödünç / İade: ödünç verme formu ve üyelerdeki kitaplar (iade alma)."""

from flask import Blueprint, flash, render_template, request

from services import kitap_servis, odunc_servis, uye_servis
from web.ortak import db, donus, islem

bp = Blueprint("odunc", __name__, url_prefix="/odunc")


@bp.route("")
def sayfa():
    b = db()
    sadece_gecikenler = request.args.get("gecikenler") == "1"
    kayitlar = odunc_servis.geciken_oduncler(b) if sadece_gecikenler else odunc_servis.aktif_oduncler(b)
    return render_template(
        "odunc.html",
        uyeler=uye_servis.uyeleri_listele(b),
        kitaplar=[k for k in kitap_servis.kitaplari_listele(b) if k["mevcut_adet"] > 0],
        kayitlar=[{"kayit": k, "gecikme": odunc_servis.gecikme_gunu(k)} for k in kayitlar],
        sadece_gecikenler=sadece_gecikenler,
        secili_uye=request.args.get("uye", type=int),
        secili_kitap=request.args.get("kitap", type=int),
        kurallar={"sure": odunc_servis.ODUNC_SURESI_GUN, "ceza": odunc_servis.GUNLUK_CEZA,
                  "maks": odunc_servis.MAKS_KITAP},
    )


@bp.route("/ver", methods=["POST"])
def ver():
    b = db()
    uye_id = request.form.get("uye_id", type=int)
    kitap_id = request.form.get("kitap_id", type=int)
    if not uye_id or not kitap_id:
        islem(_secim_eksik)
        return donus("odunc.sayfa", uye=uye_id, kitap=kitap_id)
    kitap = kitap_servis.kitap_getir(b, kitap_id)
    uye = uye_servis.uye_getir(b, uye_id)
    ad = f"'{kitap['baslik']}', {uye['ad']} {uye['soyad']} adlı üyeye" if kitap and uye else "Kitap"
    _, tamam = islem(odunc_servis.odunc_ver, b, kitap_id, uye_id,
                     basari=f"{ad} ödünç verildi. Son teslim: {odunc_servis.ODUNC_SURESI_GUN} gün sonra.")
    if not tamam:
        # Kural hatasında seçimler kaybolmasın: form aynı üye ve kitapla yeniden açılır.
        return donus("odunc.sayfa", uye=uye_id, kitap=kitap_id)
    return donus("odunc.sayfa")


@bp.route("/<int:odunc_id>/iade", methods=["POST"])
def iade(odunc_id):
    b = db()
    kayit = odunc_servis.odunc_getir(b, odunc_id)
    ceza, tamam = islem(odunc_servis.iade_al, b, odunc_id)
    if tamam:
        mesaj = f"'{kayit['baslik']}' iade alındı."
        if ceza:
            mesaj += f" Gecikme cezası: {ceza:.2f} TL".replace(".", ",")
        flash(mesaj, "basari")
    return donus("odunc.sayfa")


@bp.route("/<int:odunc_id>/ceza-ode", methods=["POST"])
def ceza_ode(odunc_id):
    b = db()
    tutar, tamam = islem(odunc_servis.ceza_ode, b, odunc_id)
    if tamam:
        flash(f"{tutar:,.2f} TL ceza tahsil edildi.".replace(",", "X").replace(".", ",").replace("X", "."),
              "basari")
    return donus("odunc.sayfa")


def _secim_eksik():
    raise ValueError("Ödünç vermek için hem üye hem kitap seçin.")
