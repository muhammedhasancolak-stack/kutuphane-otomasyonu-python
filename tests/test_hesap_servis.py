"""Giriş hesapları servisi: oluşturma kuralları, giriş doğrulama, parola değiştirme."""

import pytest

import seed
from services import hesap_servis as hs
from services import odunc_servis as os_
from services import uye_servis as us


@pytest.fixture
def uye(bos_db):
    return us.uye_ekle(bos_db, "Ayşe", "Yılmaz")


def test_yonetici_hesabi_olusturulur_ve_giris_yapar(bos_db):
    hid = hs.hesap_olustur(bos_db, "Yonetici", "gizli123", "yonetici")
    hesap = hs.giris_dogrula(bos_db, "yonetici", "gizli123")
    assert hesap["id"] == hid and hesap["rol"] == "yonetici" and hesap["uye_id"] is None


def test_parola_duz_saklanmaz_ve_hash_disari_verilmez(bos_db):
    hid = hs.hesap_olustur(bos_db, "admin", "gizli123", "yonetici")
    ozet = bos_db.execute("SELECT sifre_hash FROM kullanicilar WHERE id = ?", (hid,)).fetchone()[0]
    assert ozet != "gizli123" and "gizli123" not in ozet
    for satir in (hs.hesap_getir(bos_db, hid), hs.giris_dogrula(bos_db, "admin", "gizli123"),
                  hs.hesaplari_listele(bos_db)[0]):
        assert "sifre_hash" not in satir.keys()


def test_yanlis_parola_ve_olmayan_kullanici_none(bos_db):
    hs.hesap_olustur(bos_db, "admin", "gizli123", "yonetici")
    assert hs.giris_dogrula(bos_db, "admin", "yanlis12") is None
    assert hs.giris_dogrula(bos_db, "olmayan", "gizli123") is None
    assert hs.giris_dogrula(bos_db, "admin", None) is None
    assert hs.giris_dogrula(bos_db, None, None) is None


def test_kullanici_adi_sadelestirilir(bos_db):
    hs.hesap_olustur(bos_db, "  İrem ", "gizli123", "yonetici")
    assert hs.giris_dogrula(bos_db, "irem", "gizli123") is not None
    assert hs.giris_dogrula(bos_db, "İREM", "gizli123") is not None
    with pytest.raises(ValueError, match="zaten kullanılıyor"):
        hs.hesap_olustur(bos_db, "irem", "baska123", "yonetici")


def test_uye_hesabi(bos_db, uye):
    hid = hs.hesap_olustur(bos_db, "ayse", "gizli123", "uye", uye_id=uye)
    assert hs.hesap_getir(bos_db, hid)["uye_id"] == uye
    assert hs.giris_dogrula(bos_db, "ayse", "gizli123")["rol"] == "uye"


@pytest.mark.parametrize("ad, sifre, rol, uye_var, mesaj", [
    ("", "gizli123", "yonetici", False, "boş"),
    ("   ", "gizli123", "yonetici", False, "boş"),
    (None, "gizli123", "yonetici", False, "boş"),
    ("iki kelime", "gizli123", "yonetici", False, "boşluk"),
    ("admin", "12345", "yonetici", False, "en az 6"),
    ("admin", None, "yonetici", False, "en az 6"),
    ("admin", "gizli123", "misafir", False, "Geçersiz rol"),
    ("admin", "gizli123", "uye", False, "üye seçilmelidir"),
    ("admin", "gizli123", "yonetici", True, "bağlanamaz"),
])
def test_hesap_olusturma_kurallari(bos_db, uye, ad, sifre, rol, uye_var, mesaj):
    with pytest.raises(ValueError, match=mesaj):
        hs.hesap_olustur(bos_db, ad, sifre, rol, uye_id=uye if uye_var else None)
    assert hs.hesaplari_listele(bos_db) == []


def test_olmayan_uyeye_hesap_acilamaz(bos_db):
    with pytest.raises(ValueError, match="Üye bulunamadı"):
        hs.hesap_olustur(bos_db, "kimse", "gizli123", "uye", uye_id=999)
    with pytest.raises(ValueError, match="Geçersiz üye"):
        hs.hesap_olustur(bos_db, "kimse", "gizli123", "uye", uye_id="abc")


def test_sifre_degistir(bos_db):
    hid = hs.hesap_olustur(bos_db, "admin", "gizli123", "yonetici")
    with pytest.raises(ValueError, match="Mevcut şifre yanlış"):
        hs.sifre_degistir(bos_db, hid, "yanlis12", "yenisifre")
    with pytest.raises(ValueError, match="en az 6"):
        hs.sifre_degistir(bos_db, hid, "gizli123", "kisa")
    with pytest.raises(ValueError, match="Hesap bulunamadı"):
        hs.sifre_degistir(bos_db, 999, "gizli123", "yenisifre")

    hs.sifre_degistir(bos_db, hid, "gizli123", "yenisifre")
    assert hs.giris_dogrula(bos_db, "admin", "gizli123") is None
    assert hs.giris_dogrula(bos_db, "admin", "yenisifre")["id"] == hid


def test_hesaplar_listesi_sirali(bos_db):
    hs.hesap_olustur(bos_db, "zeki", "gizli123", "yonetici")
    hs.hesap_olustur(bos_db, "çağla", "gizli123", "yonetici")
    hs.hesap_olustur(bos_db, "can", "gizli123", "yonetici")
    assert [h["kullanici_adi"] for h in hs.hesaplari_listele(bos_db)] == ["can", "çağla", "zeki"]


def test_hesabi_olan_uye_silinemez(bos_db, uye):
    hs.hesap_olustur(bos_db, "ayse", "gizli123", "uye", uye_id=uye)
    with pytest.raises(ValueError, match="giriş hesabı var"):
        us.uye_sil(bos_db, uye)
    assert us.uye_getir(bos_db, uye) is not None


# --- Örnek verideki demo hesaplar ---


def test_demo_hesaplar_giris_yapar(dolu_db):
    for kullanici_adi, sifre, rol, eposta in seed.DEMO_HESAPLAR:
        hesap = hs.giris_dogrula(dolu_db, kullanici_adi, sifre)
        assert hesap is not None and hesap["rol"] == rol
        if eposta:
            assert us.uye_getir(dolu_db, hesap["uye_id"])["eposta"] == eposta
        else:
            assert hesap["uye_id"] is None


def test_demo_uye_hesabi_ayseye_bagli(dolu_db):
    uye_hesaplari = [h for h in hs.hesaplari_listele(dolu_db) if h["rol"] == "uye"]
    assert len(uye_hesaplari) == 1
    uye = us.uye_getir(dolu_db, uye_hesaplari[0]["uye_id"])
    assert (uye["ad"], uye["soyad"]) == ("Ayşe", "Yılmaz")


def test_veri_yukle_tekrar_calisir(dolu_db):
    """Hesaplar üyelerden önce silindiği için örnek veri tekrar yüklenebilir."""
    seed.veri_yukle(dolu_db)
    assert len(hs.hesaplari_listele(dolu_db)) == len(seed.DEMO_HESAPLAR)
    assert len(os_.odenmemis_cezalar(dolu_db)) == 1
