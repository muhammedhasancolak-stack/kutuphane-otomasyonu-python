"""Giriş ekranı ve roller (yönetici / üye): web arayüzünde yetki kontrolü."""

import pytest

from database import baglanti_al, tablolari_olustur
from seed import DEMO_HESAPLAR, veri_yukle
from web import create_app

YONETICI = next(h for h in DEMO_HESAPLAR if h[2] == "yonetici")
UYE = next(h for h in DEMO_HESAPLAR if h[2] == "uye")


@pytest.fixture
def app(tmp_path):
    yol = str(tmp_path / "test.db")
    b = baglanti_al(yol)
    tablolari_olustur(b)
    veri_yukle(b)
    b.close()
    return create_app({"TESTING": True, "VERITABANI": yol, "SECRET_KEY": "test",
                       "CSRF_KONTROL": False})


def _giris(istemci, hesap):
    return istemci.post("/giris", data={"kullanici_adi": hesap[0], "sifre": hesap[1]})


def test_girissiz_sayfalar_giris_ekranina_yonlendirir(app):
    istemci = app.test_client()
    for adres in ("/", "/kitaplar", "/uyeler", "/odunc", "/raporlar", "/oneriler", "/hesabim"):
        cevap = istemci.get(adres)
        assert cevap.status_code == 302 and "/giris" in cevap.location, adres


def test_giris_sayfasi_acilir(app):
    sayfa = app.test_client().get("/giris").get_data(as_text=True)
    assert "Kullanıcı adı" in sayfa and "Şifre" in sayfa


def test_hatali_sifre(app):
    istemci = app.test_client()
    cevap = istemci.post("/giris", data={"kullanici_adi": YONETICI[0], "sifre": "yanlis-sifre"})
    assert cevap.status_code == 200
    assert "hatalı" in cevap.get_data(as_text=True)
    assert istemci.get("/").status_code == 302


def test_yonetici_her_yere_girer(app):
    istemci = app.test_client()
    cevap = _giris(istemci, YONETICI)
    assert cevap.status_code == 302 and cevap.location.endswith("/")
    for adres in ("/", "/kitaplar", "/uyeler", "/odunc", "/raporlar", "/oneriler", "/kitaplar/yeni"):
        assert istemci.get(adres).status_code == 200, adres
    sayfa = istemci.get("/kitaplar").get_data(as_text=True)
    assert "Yeni kitap" in sayfa and "Çıkış" in sayfa


def test_giris_sonrasi_istenen_sayfaya_doner(app):
    istemci = app.test_client()
    cevap = istemci.post("/giris", data={"kullanici_adi": YONETICI[0], "sifre": YONETICI[1],
                                         "sonraki": "/raporlar"})
    assert cevap.location.endswith("/raporlar")


def test_uye_sadece_katalog_ve_hesabini_gorur(app):
    istemci = app.test_client()
    cevap = _giris(istemci, UYE)
    assert cevap.location.endswith("/hesabim")

    hesap = istemci.get("/hesabim").get_data(as_text=True)
    assert "Ayşe Yılmaz" in hesap and "Elimdeki kitaplar" in hesap and "Size önerilenler" in hesap
    assert istemci.get("/kitaplar").status_code == 200

    for adres in ("/", "/uyeler", "/odunc", "/raporlar", "/oneriler", "/kitaplar/yeni"):
        cevap = istemci.get(adres)
        assert cevap.status_code == 302 and cevap.location.endswith("/hesabim"), adres

    katalog = istemci.get("/kitaplar").get_data(as_text=True)
    assert "Yeni kitap" not in katalog


def test_uye_yazma_islemi_yapamaz(app):
    istemci = app.test_client()
    _giris(istemci, UYE)
    assert istemci.post("/kitaplar/1/sil").status_code == 403
    assert istemci.post("/odunc/ver", data={"uye_id": 1, "kitap_id": 1}).status_code == 403


def test_uye_odunc_kartinda_baskalarinin_adini_gormez(app):
    b = baglanti_al(app.config["VERITABANI"])
    kitap_id = b.execute("SELECT id FROM kitaplar WHERE baslik = 'Kozmos'").fetchone()["id"]
    b.close()
    istemci = app.test_client()
    _giris(istemci, UYE)
    sayfa = istemci.get(f"/kitaplar/{kitap_id}").get_data(as_text=True)
    assert "Ödünç kartı" in sayfa
    assert "Can Arslan" not in sayfa       # kitabı elinde tutan başka üye


def test_cikis(app):
    istemci = app.test_client()
    _giris(istemci, YONETICI)
    cevap = istemci.post("/cikis")
    assert cevap.status_code == 302 and "/giris" in cevap.location
    assert istemci.get("/").status_code == 302


def test_sifre_degistirme(app):
    istemci = app.test_client()
    _giris(istemci, UYE)
    hatali = istemci.post("/sifre", data={"eski": UYE[1], "yeni": "yeni-sifre", "yeni_tekrar": "farkli"})
    assert "aynı değil" in hatali.get_data(as_text=True)
    cevap = istemci.post("/sifre", data={"eski": UYE[1], "yeni": "yeni-sifre", "yeni_tekrar": "yeni-sifre"})
    assert cevap.status_code == 302
    istemci.post("/cikis")
    assert _giris(istemci, (UYE[0], "yeni-sifre")).location.endswith("/hesabim")


def test_yonetici_ceza_tahsil_eder(app):
    b = baglanti_al(app.config["VERITABANI"])
    kayit = b.execute("SELECT id, uye_id FROM odunc WHERE ceza > 0 AND ceza_odendi = 0").fetchone()
    b.close()
    istemci = app.test_client()
    _giris(istemci, YONETICI)
    assert "Tahsil et" in istemci.get(f"/uyeler/{kayit['uye_id']}").get_data(as_text=True)
    cevap = istemci.post(f"/odunc/{kayit['id']}/ceza-ode", follow_redirects=True)
    assert "tahsil edildi" in cevap.get_data(as_text=True)
    assert "Tahsil et" not in istemci.get(f"/uyeler/{kayit['uye_id']}").get_data(as_text=True)
