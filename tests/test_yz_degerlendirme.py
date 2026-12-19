"""Akıllı aramanın isabeti belirli bir seviyenin altına düşmesin (gerileme testi).

Eşikler, 20 Aralık 2026'daki ölçümün biraz altına konmuştur (bkz. yz_degerlendirme.py).
Akıllı arama değiştirilip bu test başarısız olursa yapay zekanın sonuçları kötüleşmiş demektir.
"""

import yz_degerlendirme as d
from services import oneri_servis


def test_akilli_arama_isabeti_korunuyor():
    sonuc = d.degerlendir(oneri_servis.akilli_ara, d.ornek_veritabani())
    assert sonuc["mrr"] >= 0.95      # ilk sonuç neredeyse her sorguda ilgili
    assert sonuc["p3"] >= 0.85       # ilk 3 sonucun büyük çoğunluğu ilgili
