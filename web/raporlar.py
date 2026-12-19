"""Raporlar: özet, popüler kitaplar, tür dağılımı, aktif üyeler, gecikme ve ceza raporları."""

from flask import Blueprint, render_template

from services import rapor_servis
from web.ortak import db, tarih_param

bp = Blueprint("raporlar", __name__, url_prefix="/raporlar")


@bp.route("")
def sayfa():
    b = db()
    baslangic, bitis = tarih_param("baslangic"), tarih_param("bitis")
    aralik = {"baslangic": baslangic, "bitis": bitis}
    return render_template(
        "raporlar.html",
        baslangic=baslangic,
        bitis=bitis,
        ozet=rapor_servis.genel_ozet(b),
        populer=rapor_servis.en_cok_okunan_kitaplar(b, limit=10, **aralik),
        turler=rapor_servis.tur_dagilimi(b, **aralik),
        aktif_uyeler=rapor_servis.en_aktif_uyeler(b, limit=10, **aralik),
        okunmayanlar=rapor_servis.hic_okunmayan_kitaplar(b),
        gecikenler=rapor_servis.gecikme_raporu(b),
        cezalar=rapor_servis.ceza_raporu(b, **aralik),
    )
