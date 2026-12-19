"""Öneriler (yapay zeka): seçilen üyeye okuma geçmişine göre kişisel kitap önerileri."""

from flask import Blueprint, render_template, request

from services import odunc_servis, oneri_servis, uye_servis
from web.ortak import db, islem

bp = Blueprint("oneriler", __name__, url_prefix="/oneriler")


@bp.route("")
def sayfa():
    b = db()
    uye_id = request.args.get("uye", type=int)
    sadece_raftakiler = request.args.get("rafta") == "1"
    uye = uye_servis.uye_getir(b, uye_id) if uye_id else None

    oneriler, okuduklari = [], []
    if uye:
        oneriler, _ = islem(oneri_servis.kitap_oner, b, uye_id, limit=8,
                            sadece_raftakiler=sadece_raftakiler)
        oneriler = oneriler or []
        gorulen = set()
        for k in odunc_servis.uye_gecmisi(b, uye_id):
            if k["kitap_id"] not in gorulen:
                gorulen.add(k["kitap_id"])
                okuduklari.append(k)

    return render_template(
        "oneriler.html",
        uyeler=uye_servis.uyeleri_listele(b),
        uye=uye,
        oneriler=oneriler,
        okuduklari=okuduklari,
        sadece_raftakiler=sadece_raftakiler,
    )
