import pytest

from services import kitap_servis as ks


def _kitap_id(b, baslik):
    return b.execute("SELECT id FROM kitaplar WHERE baslik = ?", (baslik,)).fetchone()["id"]


# --- Ekleme ---

def test_kitap_ekle_ve_getir(bos_db):
    kid = ks.kitap_ekle(bos_db, "Deneme Kitabı", "Deneme Yazar", adet=3)
    kitap = ks.kitap_getir(bos_db, kid)
    assert kitap["baslik"] == "Deneme Kitabı"
    assert kitap["toplam_adet"] == 3
    assert kitap["mevcut_adet"] == 3


@pytest.mark.parametrize("baslik, yazar", [("", "Yazar"), ("Başlık", "   "), (None, "Yazar")])
def test_bos_baslik_veya_yazar_reddedilir(bos_db, baslik, yazar):
    with pytest.raises(ValueError):
        ks.kitap_ekle(bos_db, baslik, yazar)


def test_sifir_adet_reddedilir(bos_db):
    with pytest.raises(ValueError):
        ks.kitap_ekle(bos_db, "Kitap", "Yazar", adet=0)


def test_ayni_isbn_reddedilir(bos_db):
    ks.kitap_ekle(bos_db, "Kitap 1", "Yazar", isbn="123")
    with pytest.raises(ValueError, match="ISBN"):
        ks.kitap_ekle(bos_db, "Kitap 2", "Yazar", isbn="123")


# --- Arama ---

def test_ara_turkce_harf_duyarsiz(dolu_db):
    # "İnce Memed" büyük İ ile kayıtlı; küçük harfle aranınca bulunmalı.
    assert [k["baslik"] for k in ks.kitap_ara(dolu_db, "ince memed")] == ["İnce Memed"]
    # "Kürk" içinde ü var; büyük harfle aranınca bulunmalı.
    assert [k["baslik"] for k in ks.kitap_ara(dolu_db, "KÜRK")] == ["Kürk Mantolu Madonna"]


def test_ara_yazar_ve_tur(dolu_db):
    assert len(ks.kitap_ara(dolu_db, "sabahattin")) == 3
    assert len(ks.kitap_ara(dolu_db, "polisiye")) == 4


def test_ara_sonuc_yoksa_bos_liste(dolu_db):
    assert ks.kitap_ara(dolu_db, "olmayan kitap xyz") == []


# --- Güncelleme ---

def test_guncelle_alan(dolu_db):
    kid = _kitap_id(dolu_db, "Dune")
    ks.kitap_guncelle(dolu_db, kid, yil=1966)
    assert ks.kitap_getir(dolu_db, kid)["yil"] == 1966


def test_toplam_adet_artinca_mevcut_da_artar(dolu_db):
    # Kozmos: toplam 1, 1 kopya üyede → mevcut 0
    kid = _kitap_id(dolu_db, "Kozmos")
    ks.kitap_guncelle(dolu_db, kid, toplam_adet=3)
    kitap = ks.kitap_getir(dolu_db, kid)
    assert (kitap["toplam_adet"], kitap["mevcut_adet"]) == (3, 2)


def test_toplam_adet_uyedekinden_aza_dusurulemez(dolu_db):
    kid = _kitap_id(dolu_db, "Kozmos")
    with pytest.raises(ValueError):
        ks.kitap_guncelle(dolu_db, kid, toplam_adet=0)


def test_bilinmeyen_alan_guncellenemez(dolu_db):
    kid = _kitap_id(dolu_db, "Dune")
    with pytest.raises(ValueError, match="güncellenemez"):
        ks.kitap_guncelle(dolu_db, kid, mevcut_adet=99)


# --- Silme ---

def test_gecmisi_olmayan_kitap_silinir(bos_db):
    kid = ks.kitap_ekle(bos_db, "Silinecek", "Yazar")
    ks.kitap_sil(bos_db, kid)
    assert ks.kitap_getir(bos_db, kid) is None


def test_uyedeki_kitap_silinemez(dolu_db):
    with pytest.raises(ValueError, match="üyede"):
        ks.kitap_sil(dolu_db, _kitap_id(dolu_db, "Kozmos"))


def test_gecmisi_olan_kitap_silinemez(dolu_db):
    with pytest.raises(ValueError, match="geçmişi"):
        ks.kitap_sil(dolu_db, _kitap_id(dolu_db, "Sapiens"))


def test_olmayan_kitap(dolu_db):
    assert ks.kitap_getir(dolu_db, 9999) is None
    with pytest.raises(ValueError, match="bulunamadı"):
        ks.kitap_sil(dolu_db, 9999)


# --- Türkçe sıralama ---

def test_liste_turk_alfabesine_gore_sirali(dolu_db):
    basliklar = [k["baslik"] for k in ks.kitaplari_listele(dolu_db)]
    # Ç, C'den sonra D'den önce; İ, I/ı'dan sonra J'den önce gelmeli (sona düşmemeli).
    assert basliklar.index("Cesur Yeni Dünya") < basliklar.index("Çalıkuşu") < basliklar.index("Dönüşüm")
    assert basliklar.index("Huzur") < basliklar.index("İnce Memed") < basliklar.index("Kar")
    assert basliklar[-1] == "Zamanın Kısa Tarihi"


def test_tr_sirala_anahtari():
    from database import tr_sirala_anahtari
    kelimeler = ["zeytin", "Çam", "ılık", "İnce", "cam", "Şeker", "su", "öykü", "ok", "Ağaç"]
    assert sorted(kelimeler, key=tr_sirala_anahtari) == [
        "Ağaç", "cam", "Çam", "ılık", "İnce", "ok", "öykü", "su", "Şeker", "zeytin",
    ]
