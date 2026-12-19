from datetime import date, timedelta

import pytest

from services import kitap_servis as ks
from services import odunc_servis as os_
from services import rapor_servis as rs
from services import uye_servis as us


# --- Örnek veri üzerinde (seed.py) ---

def test_en_cok_okunan_kitaplar(dolu_db):
    ilk_iki = rs.en_cok_okunan_kitaplar(dolu_db, limit=2)
    # 1984 ve Suç ve Ceza ikişer kez okundu; eşitlikte başlığa göre sıralanır.
    assert [(k["baslik"], k["okunma"]) for k in ilk_iki] == [("1984", 2), ("Suç ve Ceza", 2)]


def test_limit_uygulanir(dolu_db):
    assert len(rs.en_cok_okunan_kitaplar(dolu_db, limit=5)) == 5


def test_tur_dagilimi(dolu_db):
    dagilim = rs.tur_dagilimi(dolu_db)
    assert dagilim[0] == {"tur": "Türk Romanı", "okunma": 7, "yuzde": 22.6}
    assert sum(t["okunma"] for t in dagilim) == 31  # tüm ödünç kayıtları
    assert sum(t["yuzde"] for t in dagilim) == pytest.approx(100, abs=0.5)


def test_en_aktif_uyeler(dolu_db):
    uyeler = rs.en_aktif_uyeler(dolu_db, limit=2)
    assert [(u["ad"], u["okunma"]) for u in uyeler] == [("Ayşe", 5), ("Mehmet", 5)]
    assert uyeler[0]["elindeki"] == 1
    assert uyeler[0]["toplam_ceza"] == 30


def test_hic_okunmayan_kitaplar(dolu_db):
    basliklar = [k["baslik"] for k in rs.hic_okunmayan_kitaplar(dolu_db)]
    assert len(basliklar) == 11
    assert "İnce Memed" in basliklar and "1984" not in basliklar


def test_gecikme_raporu(dolu_db):
    rapor = rs.gecikme_raporu(dolu_db)
    assert [(g["baslik"], g["gecikme_gunu"]) for g in rapor] == [
        ("Karamazov Kardeşler", 26),
        ("Otostopçunun Galaksi Rehberi", 11),
        ("Kozmos", 6),
    ]
    assert rapor[0]["uye"] == "Ali Çelik"
    assert rapor[0]["tahmini_ceza"] == 26 * os_.GUNLUK_CEZA


def test_ceza_raporu(dolu_db):
    rapor = rs.ceza_raporu(dolu_db)
    assert [(u["ad"], u["toplam_ceza"]) for u in rapor] == [
        ("Ali", 30), ("Ayşe", 30), ("Elif", 5), ("Selin", 5),
    ]


def test_genel_ozet(dolu_db):
    ozet = rs.genel_ozet(dolu_db)
    assert ozet["kitap_cesidi"] == 40
    assert ozet["uye_sayisi"] == 10
    assert ozet["toplam_odunc"] == 31
    assert ozet["aktif_odunc"] == 7
    assert ozet["uyedeki"] == 7
    assert ozet["raftaki"] == ozet["toplam_kopya"] - 7
    assert ozet["geciken"] == 3
    assert ozet["kesin_ceza"] == 70
    assert ozet["bekleyen_ceza"] == (26 + 11 + 6) * os_.GUNLUK_CEZA


# --- Boş veritabanı ---

def test_bos_veritabaninda_raporlar_hata_vermez(bos_db):
    assert rs.en_cok_okunan_kitaplar(bos_db) == []
    assert rs.tur_dagilimi(bos_db) == []
    assert rs.en_aktif_uyeler(bos_db) == []
    assert rs.gecikme_raporu(bos_db) == []
    assert rs.ceza_raporu(bos_db) == []
    ozet = rs.genel_ozet(bos_db)
    assert ozet["toplam_kopya"] == 0 and ozet["doluluk_yuzde"] == 0.0


# --- Tarih aralığı ve canlı işlemler ---

@pytest.fixture
def aralik_db(bos_db):
    """Kasım'da 1, Aralık'ta 2 ödünç; Aralık'taki biri geç iade edildi."""
    a = ks.kitap_ekle(bos_db, "Kitap A", "Yazar", tur="Roman", adet=2)
    b = ks.kitap_ekle(bos_db, "Kitap B", "Yazar", tur="Şiir")
    u1 = us.uye_ekle(bos_db, "Ayşe", "Yılmaz")
    u2 = us.uye_ekle(bos_db, "Mehmet", "Kaya")
    os_.iade_al(bos_db, os_.odunc_ver(bos_db, a, u1, bugun=date(2026, 11, 5)), bugun=date(2026, 11, 10))
    os_.odunc_ver(bos_db, a, u2, bugun=date(2026, 12, 2))
    gec = os_.odunc_ver(bos_db, b, u1, bugun=date(2026, 12, 3))
    os_.iade_al(bos_db, gec, bugun=date(2026, 12, 3) + timedelta(days=os_.ODUNC_SURESI_GUN + 2))
    return bos_db


def test_tarih_araligi(aralik_db):
    aralik = dict(baslangic="2026-12-01", bitis=date(2026, 12, 31))
    assert [(k["baslik"], k["okunma"]) for k in rs.en_cok_okunan_kitaplar(aralik_db, **aralik)] == [
        ("Kitap A", 1), ("Kitap B", 1),
    ]
    assert [(k["baslik"], k["okunma"]) for k in rs.en_cok_okunan_kitaplar(aralik_db)][0] == ("Kitap A", 2)
    assert [t["tur"] for t in rs.tur_dagilimi(aralik_db, baslangic="2026-11-01", bitis="2026-11-30")] == ["Roman"]


def test_aralik_sinirlari_dahil(aralik_db):
    assert len(rs.en_aktif_uyeler(aralik_db, baslangic="2026-11-05", bitis="2026-11-05")) == 1


def test_ceza_raporu_iade_tarihine_gore_suzulur(aralik_db):
    assert [u["toplam_ceza"] for u in rs.ceza_raporu(aralik_db)] == [2 * os_.GUNLUK_CEZA]
    assert rs.ceza_raporu(aralik_db, bitis="2026-12-01") == []


def test_gecikme_raporu_verilen_gune_gore(aralik_db):
    # Mehmet'in 2 Aralık'ta aldığı kitap: son teslim 16 Aralık.
    assert rs.gecikme_raporu(aralik_db, bugun="2026-12-16") == []
    rapor = rs.gecikme_raporu(aralik_db, bugun="2026-12-20")
    assert [(g["uye"], g["gecikme_gunu"]) for g in rapor] == [("Mehmet Kaya", 4)]
