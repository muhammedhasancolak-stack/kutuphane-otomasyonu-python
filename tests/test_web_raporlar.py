"""Web arayüzü: Raporlar ve Öneriler sayfaları (Flask test istemcisiyle)."""

import pytest

from database import baglanti_al, tablolari_olustur
from seed import veri_yukle
from web import create_app


@pytest.fixture
def istemci(tmp_path):
    yol = str(tmp_path / "rapor.db")
    b = baglanti_al(yol)
    tablolari_olustur(b)
    veri_yukle(b)
    b.close()
    app = create_app({"TESTING": True, "VERITABANI": yol, "GIRIS_KONTROL": False,
                      "SECRET_KEY": "test", "CSRF_KONTROL": False})
    return app.test_client()


def _uye_id(istemci, ad):
    b = baglanti_al(istemci.application.config["VERITABANI"])
    uid = b.execute("SELECT id FROM uyeler WHERE ad = ?", (ad,)).fetchone()["id"]
    b.close()
    return uid


def test_raporlar_sayfasi_bolumleri(istemci):
    cevap = istemci.get("/raporlar")
    sayfa = cevap.get_data(as_text=True)
    assert cevap.status_code == 200
    for baslik in ("En çok okunan kitaplar", "Tür dağılımı", "En aktif üyeler",
                   "Hiç okunmayan kitaplar", "Gecikme raporu", "Ceza raporu", "Ödenmemiş ceza"):
        assert baslik in sayfa
    assert "Karamazov Kardeşler" in sayfa and "26 gün gecikti" in sayfa
    assert 'class="cubuk"' in sayfa
    # Ceza raporu: Ali, Ayşe, Elif ödemiş; sadece Selin'in 5 TL'si ödenmemiş
    assert sayfa.count(">ödendi<") == 3
    assert '<span class="dikkat">5,00 TL</span>' in sayfa
    assert "/uyeler/" in sayfa and "/kitaplar/" in sayfa


def test_raporlar_tarih_araligi(istemci):
    cevap = istemci.get("/raporlar?baslangic=2000-01-01&bitis=2000-12-31")
    sayfa = cevap.get_data(as_text=True)
    assert cevap.status_code == 200
    assert "Bu aralıkta ödünç kaydı yok." in sayfa
    assert "Temizle" in sayfa
    assert 'value="2000-01-01"' in sayfa


def test_raporlar_hatali_tarih_sayfayi_bozmaz(istemci):
    cevap = istemci.get("/raporlar?baslangic=abc")
    assert cevap.status_code == 200
    assert "Geçersiz tarih" in cevap.get_data(as_text=True)


def test_oneriler_uye_secilmeden(istemci):
    cevap = istemci.get("/oneriler")
    sayfa = cevap.get_data(as_text=True)
    assert cevap.status_code == 200
    assert "Öneri görmek için bir üye seçin." in sayfa
    assert "Ayşe Yılmaz" in sayfa             # seçim listesi


def test_oneriler_uye_secili(istemci):
    uid = _uye_id(istemci, "Ayşe")
    cevap = istemci.get(f"/oneriler?uye={uid}")
    sayfa = cevap.get_data(as_text=True)
    assert cevap.status_code == 200
    assert "Yapay zeka önerileri" in sayfa and "Okudukları" in sayfa
    assert "Kürk Mantolu Madonna" in sayfa    # okuduğu kitap
    assert "okuduğunuz için" in sayfa         # "neden" açıklaması
    assert "Ödünç ver" in sayfa               # yönetici (giriş gelene kadar hep True)


def test_oneriler_sadece_raftakiler_ve_yeni_uye(istemci):
    emre = _uye_id(istemci, "Emre")
    cevap = istemci.get(f"/oneriler?uye={emre}&rafta=1")
    sayfa = cevap.get_data(as_text=True)
    assert cevap.status_code == 200
    assert "Popüler:" in sayfa
    assert "rafta yok" not in sayfa


def test_oneriden_odunc_ver(istemci):
    emre = _uye_id(istemci, "Emre")
    b = baglanti_al(istemci.application.config["VERITABANI"])
    kid = b.execute("SELECT id FROM kitaplar WHERE baslik = 'Dune'").fetchone()["id"]
    b.close()
    cevap = istemci.post("/odunc/ver", data={"uye_id": emre, "kitap_id": kid,
                                              "donus": f"/oneriler?uye={emre}"})
    assert cevap.status_code == 302
    assert cevap.headers["Location"].endswith(f"/oneriler?uye={emre}")
