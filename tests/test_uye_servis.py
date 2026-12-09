from datetime import date

import pytest

from services import uye_servis as us


def _uye_id(b, eposta):
    return b.execute("SELECT id FROM uyeler WHERE eposta = ?", (eposta,)).fetchone()["id"]


# --- Ekleme ---

def test_uye_ekle_ve_getir(bos_db):
    uid = us.uye_ekle(bos_db, "Hiro", "Deneme", "0555 123 45 67", "hiro@ornek.com")
    uye = us.uye_getir(bos_db, uid)
    assert uye["ad"] == "Hiro"
    assert uye["eposta"] == "hiro@ornek.com"
    assert uye["kayit_tarihi"] == date.today().isoformat()


def test_bos_ad_reddedilir(bos_db):
    with pytest.raises(ValueError):
        us.uye_ekle(bos_db, "  ", "Soyad")


@pytest.mark.parametrize("eposta", ["ornekcom", "a@b", "@"])
def test_gecersiz_eposta_reddedilir(bos_db, eposta):
    with pytest.raises(ValueError, match="Geçersiz"):
        us.uye_ekle(bos_db, "Ad", "Soyad", eposta=eposta)


def test_ayni_eposta_reddedilir(dolu_db):
    with pytest.raises(ValueError, match="başka bir üyede"):
        us.uye_ekle(dolu_db, "Ad", "Soyad", eposta="ayse.yilmaz@ornek.com")


def test_epostasiz_birden_fazla_uye_eklenebilir(bos_db):
    us.uye_ekle(bos_db, "Bir", "Kişi")
    us.uye_ekle(bos_db, "İki", "Kişi")
    assert len(us.uyeleri_listele(bos_db)) == 2


# --- Arama ---

def test_ara_ad_soyad_birlikte(dolu_db):
    assert [u["ad"] for u in us.uye_ara(dolu_db, "ayşe yılmaz")] == ["Ayşe"]


def test_ara_turkce_harf_duyarsiz(dolu_db):
    assert [u["soyad"] for u in us.uye_ara(dolu_db, "ÖZTÜRK")] == ["Öztürk"]


def test_ara_telefon(dolu_db):
    assert len(us.uye_ara(dolu_db, "000 00 10")) == 1


# --- Güncelleme ---

def test_guncelle_telefon(dolu_db):
    uid = _uye_id(dolu_db, "can.arslan@ornek.com")
    us.uye_guncelle(dolu_db, uid, telefon="0555 999 99 99")
    assert us.uye_getir(dolu_db, uid)["telefon"] == "0555 999 99 99"


def test_kendi_epostasiyla_guncellenebilir(dolu_db):
    uid = _uye_id(dolu_db, "can.arslan@ornek.com")
    us.uye_guncelle(dolu_db, uid, eposta="can.arslan@ornek.com", ad="Can")


def test_baskasinin_epostasi_alinamaz(dolu_db):
    uid = _uye_id(dolu_db, "can.arslan@ornek.com")
    with pytest.raises(ValueError, match="başka bir üyede"):
        us.uye_guncelle(dolu_db, uid, eposta="ayse.yilmaz@ornek.com")


# --- Silme ---

def test_gecmisi_olmayan_uye_silinir(dolu_db):
    uid = _uye_id(dolu_db, "emre.yildiz@ornek.com")  # hiç ödünç almamış
    us.uye_sil(dolu_db, uid)
    assert us.uye_getir(dolu_db, uid) is None


def test_kitabi_olan_uye_silinemez(dolu_db):
    with pytest.raises(ValueError, match="iade etmediği 1 kitap"):
        us.uye_sil(dolu_db, _uye_id(dolu_db, "ali.celik@ornek.com"))


def test_gecmisi_olan_uye_silinemez(dolu_db):
    with pytest.raises(ValueError, match="geçmişi"):
        us.uye_sil(dolu_db, _uye_id(dolu_db, "deniz.ozturk@ornek.com"))
