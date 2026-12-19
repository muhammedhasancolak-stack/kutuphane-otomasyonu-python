"""Web arayüzü (v2) form testleri: kitap, üye, ödünç ve iade işlemleri.

Örnek veri değişebileceği için testler sabit sayılara dayanmaz: gereken kayıtlar
ya formdan eklenir ya da test veritabanından SQL ile bulunur.
"""

import html
from datetime import date

import pytest

from database import baglanti_al, tablolari_olustur
from seed import veri_yukle
from services import odunc_servis
from web import create_app


def _veritabani_hazirla(tmp_path):
    yol = str(tmp_path / "test.db")
    b = baglanti_al(yol)
    tablolari_olustur(b)
    veri_yukle(b)
    b.close()
    return yol


@pytest.fixture
def istemci(tmp_path):
    yol = _veritabani_hazirla(tmp_path)
    app = create_app({"TESTING": True, "VERITABANI": yol, "GIRIS_KONTROL": False,
                      "SECRET_KEY": "test", "CSRF_KONTROL": False})
    return app.test_client()


def _sorgu(istemci, sql, parametreler=()):
    b = baglanti_al(istemci.application.config["VERITABANI"])
    satirlar = b.execute(sql, parametreler).fetchall()
    b.close()
    return satirlar


def _sayfa(cevap):
    """Sayfa metni; HTML kaçışları (&#39; gibi) çözülmüş olarak."""
    return html.unescape(cevap.get_data(as_text=True))


def _kitap_sayisi(istemci):
    return _sorgu(istemci, "SELECT COUNT(*) AS n FROM kitaplar")[0]["n"]


def _kitap_ekle(istemci, **alanlar):
    veri = {"baslik": "Test Kitabı", "yazar": "Deneme Yazar", "tur": "Roman",
            "yil": "2020", "isbn": "", "aciklama": "Bir deneme kitabı.", "adet": "2"}
    veri.update(alanlar)
    return istemci.post("/kitaplar/yeni", data=veri)


def _uye_ekle(istemci, **alanlar):
    veri = {"ad": "Deniz", "soyad": "Test", "telefon": "0532 111 22 33", "eposta": "deniz@test.com"}
    veri.update(alanlar)
    return istemci.post("/uyeler/yeni", data=veri)


# --- Kitaplar ---

def test_kitap_ekleme_basarili(istemci):
    cevap = _kitap_ekle(istemci)
    assert cevap.status_code == 302
    kayit = _sorgu(istemci, "SELECT * FROM kitaplar WHERE baslik = 'Test Kitabı'")
    assert len(kayit) == 1
    assert kayit[0]["yil"] == 2020 and kayit[0]["toplam_adet"] == 2
    assert cevap.headers["Location"].endswith(f"/kitaplar/{kayit[0]['id']}")

    sayfa = _sayfa(istemci.get(cevap.headers["Location"]))
    assert "bildirim-basari" in sayfa and "eklendi" in sayfa


def test_kitap_ekleme_hatali_yil(istemci):
    once = _kitap_sayisi(istemci)
    cevap = _kitap_ekle(istemci, yil="abc")
    assert cevap.status_code == 200
    sayfa = _sayfa(cevap)
    assert "bildirim-hata" in sayfa and "Yıl" in sayfa
    assert 'value="Test Kitabı"' in sayfa        # girilen değerler kaybolmaz
    assert _kitap_sayisi(istemci) == once


def test_kitap_formu_aciliyor(istemci):
    assert istemci.get("/kitaplar/yeni").status_code == 200
    kid = _sorgu(istemci, "SELECT id FROM kitaplar LIMIT 1")[0]["id"]
    assert istemci.get(f"/kitaplar/{kid}/duzenle").status_code == 200


def test_kitap_duzenleme(istemci):
    _kitap_ekle(istemci)
    kid = _sorgu(istemci, "SELECT id FROM kitaplar WHERE baslik = 'Test Kitabı'")[0]["id"]
    cevap = istemci.post(f"/kitaplar/{kid}/duzenle", data={
        "baslik": "Yeni Başlık", "yazar": "Deneme Yazar", "tur": "Deneme", "yil": "2021",
        "isbn": "", "aciklama": "", "adet": "3"}, follow_redirects=True)
    assert cevap.status_code == 200
    assert "güncellendi" in _sayfa(cevap)
    kitap = _sorgu(istemci, "SELECT * FROM kitaplar WHERE id = ?", (kid,))[0]
    assert kitap["baslik"] == "Yeni Başlık" and kitap["toplam_adet"] == 3 and kitap["yil"] == 2021


def test_kitap_duzenleme_hatali_adet(istemci):
    _kitap_ekle(istemci)
    kid = _sorgu(istemci, "SELECT id FROM kitaplar WHERE baslik = 'Test Kitabı'")[0]["id"]
    cevap = istemci.post(f"/kitaplar/{kid}/duzenle", data={
        "baslik": "Test Kitabı", "yazar": "Deneme Yazar", "tur": "", "yil": "",
        "isbn": "", "aciklama": "", "adet": "iki"})
    assert cevap.status_code == 200
    assert "bildirim-hata" in _sayfa(cevap)
    assert _sorgu(istemci, "SELECT toplam_adet FROM kitaplar WHERE id = ?", (kid,))[0]["toplam_adet"] == 2


def test_gecmisi_olmayan_kitap_silinir(istemci):
    _kitap_ekle(istemci)
    kid = _sorgu(istemci, "SELECT id FROM kitaplar WHERE baslik = 'Test Kitabı'")[0]["id"]
    cevap = istemci.post(f"/kitaplar/{kid}/sil", follow_redirects=True)
    assert cevap.status_code == 200
    assert "silindi" in _sayfa(cevap)
    assert _sorgu(istemci, "SELECT 1 FROM kitaplar WHERE id = ?", (kid,)) == []


def test_gecmisi_olan_kitap_silinmez(istemci):
    kid = _sorgu(istemci, "SELECT kitap_id FROM odunc LIMIT 1")[0]["kitap_id"]
    cevap = istemci.post(f"/kitaplar/{kid}/sil", follow_redirects=True)
    sayfa = _sayfa(cevap)
    assert cevap.status_code == 200
    assert "bildirim-hata" in sayfa and "silinemez" in sayfa
    assert len(_sorgu(istemci, "SELECT 1 FROM kitaplar WHERE id = ?", (kid,))) == 1


def test_kitap_detayda_yonetici_dugmeleri(istemci):
    kid = _sorgu(istemci, "SELECT id FROM kitaplar WHERE mevcut_adet > 0 LIMIT 1")[0]["id"]
    sayfa = _sayfa(istemci.get(f"/kitaplar/{kid}"))
    assert f"/kitaplar/{kid}/duzenle" in sayfa
    assert f"/kitaplar/{kid}/sil" in sayfa
    assert f"/odunc?kitap={kid}" in sayfa
    assert "Yeni kitap" in _sayfa(istemci.get("/kitaplar"))


# --- Üyeler ---

def test_uye_listesi_ve_detay(istemci):
    cevap = istemci.get("/uyeler")
    sayfa = _sayfa(cevap)
    assert cevap.status_code == 200
    assert "Yeni üye" in sayfa
    assert "gün gecikti" in sayfa               # örnek veride gecikmiş üye var

    uid = _sorgu(istemci, "SELECT uye_id FROM odunc WHERE iade_tarihi IS NULL LIMIT 1")[0]["uye_id"]
    cevap = istemci.get(f"/uyeler/{uid}")
    sayfa = _sayfa(cevap)
    assert cevap.status_code == 200
    assert "Elindeki kitaplar" in sayfa and "Ödünç geçmişi" in sayfa
    assert "Bu üyeye önerilenler" in sayfa
    assert "İade al" in sayfa


def test_uye_arama(istemci):
    uye = _sorgu(istemci, "SELECT ad, soyad FROM uyeler LIMIT 1")[0]
    sayfa = _sayfa(istemci.get("/uyeler", query_string={"q": uye["soyad"]}))
    assert f"{uye['ad']} {uye['soyad']}" in sayfa


def test_olmayan_uye_404(istemci):
    assert istemci.get("/uyeler/9999").status_code == 404


def test_uye_ekle_duzenle_sil(istemci):
    assert istemci.get("/uyeler/yeni").status_code == 200
    cevap = _uye_ekle(istemci)
    assert cevap.status_code == 302
    uid = _sorgu(istemci, "SELECT id FROM uyeler WHERE eposta = 'deniz@test.com'")[0]["id"]

    assert istemci.get(f"/uyeler/{uid}/duzenle").status_code == 200
    cevap = istemci.post(f"/uyeler/{uid}/duzenle", data={
        "ad": "Deniz", "soyad": "Yeni", "telefon": "", "eposta": "deniz@test.com"},
        follow_redirects=True)
    assert "güncellendi" in _sayfa(cevap)
    assert _sorgu(istemci, "SELECT soyad FROM uyeler WHERE id = ?", (uid,))[0]["soyad"] == "Yeni"

    cevap = istemci.post(f"/uyeler/{uid}/sil", follow_redirects=True)
    assert "silindi" in _sayfa(cevap)
    assert _sorgu(istemci, "SELECT 1 FROM uyeler WHERE id = ?", (uid,)) == []


def test_uye_ekleme_hatali_telefon(istemci):
    cevap = _uye_ekle(istemci, telefon="12ab")
    sayfa = _sayfa(cevap)
    assert cevap.status_code == 200
    assert "bildirim-hata" in sayfa and "telefon" in sayfa.lower()
    assert _sorgu(istemci, "SELECT 1 FROM uyeler WHERE eposta = 'deniz@test.com'") == []


def test_gecmisi_olan_uye_silinmez(istemci):
    uid = _sorgu(istemci, "SELECT uye_id FROM odunc LIMIT 1")[0]["uye_id"]
    cevap = istemci.post(f"/uyeler/{uid}/sil", follow_redirects=True)
    assert "bildirim-hata" in _sayfa(cevap)
    assert len(_sorgu(istemci, "SELECT 1 FROM uyeler WHERE id = ?", (uid,))) == 1


# --- Ödünç / İade ---

def test_odunc_sayfasi(istemci):
    cevap = istemci.get("/odunc")
    sayfa = _sayfa(cevap)
    assert cevap.status_code == 200
    assert "Ödünç ver" in sayfa and "Üyelerdeki kitaplar" in sayfa
    sayfa = _sayfa(istemci.get("/odunc?gecikenler=1"))
    assert "gün gecikti" in sayfa
    assert "Süresi içinde" not in sayfa


def test_odunc_sayfasi_secimleri_hatirlar(istemci):
    kid = _sorgu(istemci, "SELECT id FROM kitaplar WHERE mevcut_adet > 0 LIMIT 1")[0]["id"]
    sayfa = _sayfa(istemci.get(f"/odunc?kitap={kid}"))
    assert f'<option value="{kid}" selected>' in sayfa


def test_odunc_verme_basarili(istemci):
    _uye_ekle(istemci)
    uid = _sorgu(istemci, "SELECT id FROM uyeler WHERE eposta = 'deniz@test.com'")[0]["id"]
    kitap = _sorgu(istemci, "SELECT id, mevcut_adet FROM kitaplar WHERE mevcut_adet > 0 LIMIT 1")[0]
    cevap = istemci.post("/odunc/ver", data={"uye_id": uid, "kitap_id": kitap["id"]},
                         follow_redirects=True)
    assert cevap.status_code == 200
    assert "ödünç verildi" in _sayfa(cevap)
    assert len(_sorgu(istemci, "SELECT 1 FROM odunc WHERE uye_id = ? AND iade_tarihi IS NULL", (uid,))) == 1
    yeni = _sorgu(istemci, "SELECT mevcut_adet FROM kitaplar WHERE id = ?", (kitap["id"],))[0]
    assert yeni["mevcut_adet"] == kitap["mevcut_adet"] - 1


def test_odunc_verme_secim_eksik(istemci):
    cevap = istemci.post("/odunc/ver", data={"uye_id": "", "kitap_id": ""}, follow_redirects=True)
    assert "bildirim-hata" in _sayfa(cevap)


def test_gecikmis_kitabi_olan_uyeye_odunc_verilmez(istemci):
    bugun = date.today().isoformat()
    uid = _sorgu(istemci, "SELECT uye_id FROM odunc WHERE iade_tarihi IS NULL AND son_teslim < ? LIMIT 1",
                 (bugun,))[0]["uye_id"]
    kid = _sorgu(istemci, """SELECT id FROM kitaplar WHERE mevcut_adet > 0 AND id NOT IN
                             (SELECT kitap_id FROM odunc WHERE uye_id = ? AND iade_tarihi IS NULL)
                             LIMIT 1""", (uid,))[0]["id"]
    once = len(_sorgu(istemci, "SELECT 1 FROM odunc"))
    cevap = istemci.post("/odunc/ver", data={"uye_id": uid, "kitap_id": kid}, follow_redirects=True)
    sayfa = _sayfa(cevap)
    assert "bildirim-hata" in sayfa and "gecikmiş" in sayfa
    assert len(_sorgu(istemci, "SELECT 1 FROM odunc")) == once
    assert f'<option value="{uid}" selected>' in sayfa     # seçimler korunur


def test_iade_alma(istemci):
    bugun = date.today().isoformat()
    kayit = _sorgu(istemci, "SELECT id, kitap_id FROM odunc WHERE iade_tarihi IS NULL AND son_teslim >= ? LIMIT 1",
                   (bugun,))[0]
    cevap = istemci.post(f"/odunc/{kayit['id']}/iade", follow_redirects=True)
    sayfa = _sayfa(cevap)
    assert "iade alındı" in sayfa
    assert "Gecikme cezası" not in sayfa
    assert _sorgu(istemci, "SELECT iade_tarihi FROM odunc WHERE id = ?", (kayit["id"],))[0]["iade_tarihi"] == bugun


def test_gecikmis_iadede_ceza_mesaji(istemci):
    bugun = date.today()
    kayit = _sorgu(istemci, "SELECT * FROM odunc WHERE iade_tarihi IS NULL AND son_teslim < ? LIMIT 1",
                   (bugun.isoformat(),))[0]
    beklenen = odunc_servis.ceza_hesapla(kayit["son_teslim"], bugun)
    cevap = istemci.post(f"/odunc/{kayit['id']}/iade", follow_redirects=True)
    sayfa = _sayfa(cevap)
    assert f"Gecikme cezası: {beklenen:.2f} TL".replace(".", ",") in sayfa
    assert _sorgu(istemci, "SELECT ceza FROM odunc WHERE id = ?", (kayit["id"],))[0]["ceza"] == beklenen


def test_iade_donus_adresine_yonlendirir(istemci):
    kayit = _sorgu(istemci, "SELECT id, uye_id FROM odunc WHERE iade_tarihi IS NULL LIMIT 1")[0]
    cevap = istemci.post(f"/odunc/{kayit['id']}/iade", data={"donus": f"/uyeler/{kayit['uye_id']}"})
    assert cevap.status_code == 302
    assert cevap.headers["Location"].endswith(f"/uyeler/{kayit['uye_id']}")


def test_iki_kez_iade_hata_verir(istemci):
    kayit = _sorgu(istemci, "SELECT id FROM odunc WHERE iade_tarihi IS NOT NULL LIMIT 1")[0]
    cevap = istemci.post(f"/odunc/{kayit['id']}/iade", follow_redirects=True)
    assert "bildirim-hata" in _sayfa(cevap)


# --- CSRF ---

def test_csrf_anahtarsiz_post_reddedilir(tmp_path):
    yol = _veritabani_hazirla(tmp_path)
    app = create_app({"TESTING": True, "VERITABANI": yol, "GIRIS_KONTROL": False, "SECRET_KEY": "test", "CSRF_KONTROL": True})
    istemci = app.test_client()
    once = len(_sorgu(istemci, "SELECT 1 FROM kitaplar"))
    cevap = istemci.post("/kitaplar/yeni", data={"baslik": "X", "yazar": "Y", "adet": "1"})
    assert cevap.status_code == 400
    assert len(_sorgu(istemci, "SELECT 1 FROM kitaplar")) == once


def test_csrf_anahtarli_post_kabul_edilir(tmp_path):
    yol = _veritabani_hazirla(tmp_path)
    app = create_app({"TESTING": True, "VERITABANI": yol, "GIRIS_KONTROL": False, "SECRET_KEY": "test", "CSRF_KONTROL": True})
    istemci = app.test_client()
    istemci.get("/kitaplar/yeni")                 # oturuma anahtar yazılır
    with istemci.session_transaction() as oturum:
        anahtar = oturum["csrf"]
    cevap = istemci.post("/kitaplar/yeni", data={"csrf": anahtar, "baslik": "CSRF Kitabı",
                                                 "yazar": "Y", "adet": "1"})
    assert cevap.status_code == 302
