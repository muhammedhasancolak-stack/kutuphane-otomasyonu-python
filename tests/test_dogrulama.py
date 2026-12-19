"""Giriş kontrolleri: web formundan metin olarak gelen değerler ve hatalı girişler."""

from datetime import date

import pytest

from services import dogrulama
from services import kitap_servis as ks
from services import uye_servis as us


# --- Yardımcı fonksiyonlar ---

@pytest.mark.parametrize("deger, beklenen", [("3", 3), (" 12 ", 12), (7, 7)])
def test_tam_sayi_metinden_cevirir(deger, beklenen):
    assert dogrulama.tam_sayi(deger, "Adet") == beklenen


@pytest.mark.parametrize("deger", ["abc", "2.5", True])
def test_tam_sayi_gecersiz(deger):
    with pytest.raises(ValueError, match="tam sayı"):
        dogrulama.tam_sayi(deger, "Adet")


def test_tam_sayi_bos():
    assert dogrulama.tam_sayi("", "Yıl", bos_olabilir=True) is None
    with pytest.raises(ValueError, match="boş"):
        dogrulama.tam_sayi("  ", "Adet")


def test_metin():
    assert dogrulama.metin("  Roman ") == "Roman"
    assert dogrulama.metin("   ") is None
    assert dogrulama.metin(None) is None


@pytest.mark.parametrize("numara", ["0555 000 00 01", "+90 (555) 123-45-67", "05551234567"])
def test_gecerli_telefon(numara):
    assert dogrulama.telefon(numara) == numara


@pytest.mark.parametrize("numara", ["12345", "0555 abc 00 01", "0555 000 00 01 22 33"])
def test_gecersiz_telefon(numara):
    with pytest.raises(ValueError, match="telefon"):
        dogrulama.telefon(numara)


# --- Kitap servisi: web formu gibi metin değerler ---

def test_kitap_ekle_metin_degerler(bos_db):
    kid = ks.kitap_ekle(bos_db, " Beyaz Diş ", "Jack London", tur="", yil="1906", adet="2", isbn="")
    kitap = ks.kitap_getir(bos_db, kid)
    assert (kitap["baslik"], kitap["yil"], kitap["toplam_adet"]) == ("Beyaz Diş", 1906, 2)
    assert kitap["tur"] is None and kitap["isbn"] is None


@pytest.mark.parametrize("yil", ["abc", "-5", "0", str(date.today().year + 2)])
def test_kitap_ekle_gecersiz_yil(bos_db, yil):
    with pytest.raises(ValueError, match="Yıl"):
        ks.kitap_ekle(bos_db, "Kitap", "Yazar", yil=yil)


@pytest.mark.parametrize("adet", ["abc", "0", ""])
def test_kitap_ekle_gecersiz_adet(bos_db, adet):
    with pytest.raises(ValueError, match="Adet"):
        ks.kitap_ekle(bos_db, "Kitap", "Yazar", adet=adet)


def test_bos_isbn_tekrar_kontrolune_takilmaz(bos_db):
    ks.kitap_ekle(bos_db, "Bir", "Yazar", isbn="")
    ks.kitap_ekle(bos_db, "İki", "Yazar", isbn="  ")
    assert len(ks.kitaplari_listele(bos_db)) == 2


def test_kitap_guncelle_metin_degerler(bos_db):
    kid = ks.kitap_ekle(bos_db, "Kitap", "Yazar", adet=1)
    ks.kitap_guncelle(bos_db, kid, yil="2001", toplam_adet="4", tur="  ")
    kitap = ks.kitap_getir(bos_db, kid)
    assert (kitap["yil"], kitap["toplam_adet"], kitap["mevcut_adet"], kitap["tur"]) == (2001, 4, 4, None)


@pytest.mark.parametrize("alanlar", [{"yil": "abc"}, {"toplam_adet": "x"}, {"toplam_adet": "0"}])
def test_kitap_guncelle_gecersiz(bos_db, alanlar):
    kid = ks.kitap_ekle(bos_db, "Kitap", "Yazar")
    with pytest.raises(ValueError):
        ks.kitap_guncelle(bos_db, kid, **alanlar)


# --- Üye servisi ---

def test_uye_ekle_gecersiz_telefon(bos_db):
    with pytest.raises(ValueError, match="telefon"):
        us.uye_ekle(bos_db, "Ad", "Soyad", telefon="123")


def test_uye_ekle_bos_degerler_none_olur(bos_db):
    uid = us.uye_ekle(bos_db, " Ad ", " Soyad ", telefon="", eposta="  ")
    uye = us.uye_getir(bos_db, uid)
    assert (uye["ad"], uye["telefon"], uye["eposta"]) == ("Ad", None, None)


def test_uye_guncelle_gecersiz_telefon(bos_db):
    uid = us.uye_ekle(bos_db, "Ad", "Soyad")
    with pytest.raises(ValueError, match="telefon"):
        us.uye_guncelle(bos_db, uid, telefon="abc")
