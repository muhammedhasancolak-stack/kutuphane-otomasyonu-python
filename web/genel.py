"""Genel bakış (ana sayfa)."""

from flask import Blueprint, render_template

from services import rapor_servis
from web.ortak import db

bp = Blueprint("genel", __name__)


@bp.route("/")
def ana_sayfa():
    b = db()
    return render_template(
        "ana_sayfa.html",
        ozet=rapor_servis.genel_ozet(b),
        gecikenler=rapor_servis.gecikme_raporu(b),
        populer=rapor_servis.en_cok_okunan_kitaplar(b, limit=5),
    )
