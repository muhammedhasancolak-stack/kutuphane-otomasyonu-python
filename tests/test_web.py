"""Web arayüzü (v2) sayfa testleri: Flask test istemcisiyle.

Her istek kendi bağlantısını açtığı için ":memory:" kullanılamaz; testler geçici bir
dosya veritabanı (tmp_path) kullanır ve seed.py'deki örnek veriyi yükler.
"""

import pytest

from database import baglanti_al, tablolari_olustur
from seed import veri_yukle
from web import create_app


@pytest.fixture
def istemci(tmp_path):
    yol = str(tmp_path / "test.db")
    b = baglanti_al(yol)
    tablolari_olustur(b)
    veri_yukle(b)
    b.close()
    app = create_app({"TESTING": True, "VERITABANI": yol, "GIRIS_KONTROL": False,
                      "SECRET_KEY": "test-anahtari", "CSRF_KONTROL": False})
    return app.test_client()


def _kitap_id(istemci, baslik):
    yol = istemci.application.config["VERITABANI"]
    b = baglanti_al(yol)
    kid = b.execute("SELECT id FROM kitaplar WHERE baslik = ?", (baslik,)).fetchone()["id"]
    b.close()
    return kid


def test_ana_sayfa_ozet_ve_gecikenler(istemci):
    cevap = istemci.get("/")
    sayfa = cevap.get_data(as_text=True)
    assert cevap.status_code == 200
    assert "Genel bakış" in sayfa
    assert "Karamazov Kardeşler" in sayfa      # gecikmedeki kitaplar tablosu
    assert "26 gün gecikti" in sayfa


def test_kitaplar_listesi_ve_gecikme_etiketi(istemci):
    sayfa = istemci.get("/kitaplar").get_data(as_text=True)
    assert "Kürk Mantolu Madonna" in sayfa
    assert "40 kayıt · 3 gecikme" in sayfa
    assert "6 gün gecikti" in sayfa             # Kozmos
    # Türk alfabesi sırası: Çalıkuşu, Cesur Yeni Dünya'dan sonra gelir
    assert sayfa.index("Cesur Yeni Dünya") < sayfa.index("Çalıkuşu") < sayfa.index("Dönüşüm")


def test_kitap_arama(istemci):
    sayfa = istemci.get("/kitaplar?q=sabahattin").get_data(as_text=True)
    assert "Kuyucaklı Yusuf" in sayfa
    assert "Dune" not in sayfa


def test_akilli_arama(istemci):
    sayfa = istemci.get("/kitaplar?q=uzay+yolculuğu&akilli=1").get_data(as_text=True)
    assert "Akıllı arama kitapları" in sayfa
    assert "Otostopçunun Galaksi Rehberi" in sayfa


def test_kitap_detay_odunc_karti_ve_uyari(istemci):
    cevap = istemci.get(f"/kitaplar/{_kitap_id(istemci, 'Kozmos')}")
    sayfa = cevap.get_data(as_text=True)
    assert cevap.status_code == 200
    assert "Ödünç kartı" in sayfa
    assert "Can Arslan" in sayfa                # kitabı elinde tutan üye
    assert "6 gün · 30,00 TL ceza" in sayfa     # alt uyarı şeridi
    assert "Bu kitaba benzeyenler" in sayfa


def test_gecikmesiz_kitapta_uyari_yok(istemci):
    sayfa = istemci.get(f"/kitaplar/{_kitap_id(istemci, 'Dune')}").get_data(as_text=True)
    assert "Ödünç kartı" in sayfa
    assert "Gecikmede" not in sayfa


def test_olmayan_kitap_404(istemci):
    cevap = istemci.get("/kitaplar/9999")
    assert cevap.status_code == 404
    assert "Sayfa bulunamadı" in cevap.get_data(as_text=True)


def test_para_ve_tarih_filtreleri(istemci):
    app = istemci.application
    assert app.jinja_env.filters["para"](1234.5) == "1.234,50 TL"
    assert app.jinja_env.filters["tarih"]("2026-12-03") == "03.12.2026"
    assert app.jinja_env.filters["tarih"](None) == "—"
