"""Ceza ödeme takibi: ödenmemiş ceza ödünç vermeyi engeller, ceza_ode ile kapanır."""

import sqlite3
from datetime import date, timedelta

import pytest

from database import baglanti_al, tablolari_olustur
from services import kitap_servis as ks
from services import odunc_servis as os_
from services import rapor_servis as rs
from services import uye_servis as us

GUN = date(2026, 12, 1)


def _gec_iade_edilmis(b, gecikme=3):
    """Bir kitabı `gecikme` gün geç iade etmiş bir üye hazırlar. (uye_id, kitap_id, odunc_id)"""
    kid = ks.kitap_ekle(b, "Tek Kopya", "Yazar A", adet=2)
    uid = us.uye_ekle(b, "Ayşe", "Yılmaz")
    oid = os_.odunc_ver(b, kid, uid, bugun=GUN)
    os_.iade_al(b, oid, bugun=GUN + timedelta(days=os_.ODUNC_SURESI_GUN + gecikme))
    return uid, kid, oid


def test_gec_iadede_ceza_odenmemis_yazilir(bos_db):
    uid, _, oid = _gec_iade_edilmis(bos_db)
    assert os_.odunc_getir(bos_db, oid)["ceza_odendi"] == 0
    assert os_.uyenin_odenmemis_cezasi(bos_db, uid) == 3 * os_.GUNLUK_CEZA


def test_odenmemis_ceza_odunc_vermeyi_engeller(bos_db):
    uid, kid, _ = _gec_iade_edilmis(bos_db)
    with pytest.raises(ValueError, match=r"ödenmemiş 15,00 TL cezası var"):
        os_.odunc_ver(bos_db, kid, uid, bugun=GUN + timedelta(days=30))


def test_ceza_odenince_odunc_verilebilir(bos_db):
    uid, kid, oid = _gec_iade_edilmis(bos_db)
    assert os_.ceza_ode(bos_db, oid) == 3 * os_.GUNLUK_CEZA
    assert os_.odunc_getir(bos_db, oid)["ceza_odendi"] == 1
    assert os_.uyenin_odenmemis_cezasi(bos_db, uid) == 0
    os_.odunc_ver(bos_db, kid, uid, bugun=GUN + timedelta(days=30))


def test_gecikme_kontrolu_cezadan_once_gelir(bos_db):
    """Hem gecikmiş kitabı hem ödenmemiş cezası olan üyeye önce iade uyarısı verilir."""
    uid, kid, _ = _gec_iade_edilmis(bos_db)
    diger = ks.kitap_ekle(bos_db, "Diğer", "Yazar B")
    bos_db.execute(
        "INSERT INTO odunc (kitap_id, uye_id, verilis_tarihi, son_teslim) VALUES (?, ?, ?, ?)",
        (diger, uid, "2026-11-01", "2026-11-15"),
    )
    with pytest.raises(ValueError, match="gecikmiş"):
        os_.odunc_ver(bos_db, kid, uid, bugun=GUN + timedelta(days=30))


def test_ceza_ode_hatalari(bos_db):
    _, kid, oid = _gec_iade_edilmis(bos_db)
    with pytest.raises(ValueError, match="bulunamadı"):
        os_.ceza_ode(bos_db, 999)

    temiz_uye = us.uye_ekle(bos_db, "Mehmet", "Kaya")
    cezasiz = os_.odunc_ver(bos_db, kid, temiz_uye, bugun=GUN)
    with pytest.raises(ValueError, match="ödenecek ceza yok"):
        os_.ceza_ode(bos_db, cezasiz)          # henüz iade edilmemiş, ceza yok
    os_.iade_al(bos_db, cezasiz, bugun=GUN + timedelta(days=2))
    with pytest.raises(ValueError, match="ödenecek ceza yok"):
        os_.ceza_ode(bos_db, cezasiz)          # zamanında iade

    os_.ceza_ode(bos_db, oid)
    with pytest.raises(ValueError, match="zaten ödenmiş"):
        os_.ceza_ode(bos_db, oid)


def test_odenmemis_cezalar_listesi(bos_db):
    uid, _, oid = _gec_iade_edilmis(bos_db)
    liste = os_.odenmemis_cezalar(bos_db)
    assert [(k["id"], k["ad"], k["baslik"], k["ceza"]) for k in liste] == [
        (oid, "Ayşe", "Tek Kopya", 15.0)
    ]
    os_.ceza_ode(bos_db, oid)
    assert os_.odenmemis_cezalar(bos_db) == []


# --- Örnek veri ve raporlar ---


def test_ornek_veride_tek_odenmemis_ceza(dolu_db):
    liste = os_.odenmemis_cezalar(dolu_db)
    assert [(k["ad"], k["baslik"], k["ceza"]) for k in liste] == [("Selin", "Kar", 5.0)]
    selin = dolu_db.execute("SELECT id FROM uyeler WHERE ad = 'Selin'").fetchone()["id"]
    kitap = dolu_db.execute("SELECT id FROM kitaplar WHERE baslik = 'Dune'").fetchone()["id"]
    with pytest.raises(ValueError, match="ödenmemiş 5,00 TL"):
        os_.odunc_ver(dolu_db, kitap, selin)


def test_raporlarda_odenmemis_ceza(dolu_db):
    ozet = rs.genel_ozet(dolu_db)
    assert ozet["odenmemis_ceza"] == 5
    assert ozet["kesin_ceza"] == 70          # eski anahtar değişmedi
    rapor = {u["ad"]: u for u in rs.ceza_raporu(dolu_db)}
    assert rapor["Selin"]["odenmemis"] == 5
    assert rapor["Ali"]["odenmemis"] == 0 and rapor["Ali"]["toplam_ceza"] == 30


def test_gecikme_raporunda_kitap_ve_uye_id(dolu_db):
    satir = rs.gecikme_raporu(dolu_db)[0]
    kitap = dolu_db.execute("SELECT baslik FROM kitaplar WHERE id = ?", (satir["kitap_id"],)).fetchone()
    uye = dolu_db.execute("SELECT ad FROM uyeler WHERE id = ?", (satir["uye_id"],)).fetchone()
    assert kitap["baslik"] == satir["baslik"]
    assert satir["uye"].startswith(uye["ad"])


def test_bos_veritabaninda_odenmemis_ceza_sifir(bos_db):
    assert rs.genel_ozet(bos_db)["odenmemis_ceza"] == 0
    assert os_.odenmemis_cezalar(bos_db) == []


# --- Eski veritabanının güncellenmesi ---


def test_eski_veritabani_goc_ettirilir(tmp_path):
    """ceza_odendi sütunu ve kullanicilar tablosu olmadan oluşturulmuş eski bir dosya."""
    yol = str(tmp_path / "eski.db")
    eski = sqlite3.connect(yol)
    eski.executescript(
        """
        CREATE TABLE kitaplar (id INTEGER PRIMARY KEY AUTOINCREMENT, isbn TEXT UNIQUE,
            baslik TEXT NOT NULL, yazar TEXT NOT NULL, tur TEXT, yil INTEGER, aciklama TEXT,
            toplam_adet INTEGER NOT NULL DEFAULT 1, mevcut_adet INTEGER NOT NULL DEFAULT 1);
        CREATE TABLE uyeler (id INTEGER PRIMARY KEY AUTOINCREMENT, ad TEXT NOT NULL,
            soyad TEXT NOT NULL, telefon TEXT, eposta TEXT UNIQUE,
            kayit_tarihi TEXT NOT NULL DEFAULT (date('now')));
        CREATE TABLE odunc (id INTEGER PRIMARY KEY AUTOINCREMENT,
            kitap_id INTEGER NOT NULL REFERENCES kitaplar(id),
            uye_id INTEGER NOT NULL REFERENCES uyeler(id),
            verilis_tarihi TEXT NOT NULL, son_teslim TEXT NOT NULL, iade_tarihi TEXT,
            ceza REAL NOT NULL DEFAULT 0);
        INSERT INTO kitaplar (baslik, yazar) VALUES ('Eski Kitap', 'Yazar');
        INSERT INTO uyeler (ad, soyad) VALUES ('Eski', 'Üye');
        INSERT INTO odunc (kitap_id, uye_id, verilis_tarihi, son_teslim, iade_tarihi, ceza)
            VALUES (1, 1, '2026-10-01', '2026-10-15', '2026-10-18', 15);
        """
    )
    eski.commit()
    eski.close()

    b = baglanti_al(yol)
    tablolari_olustur(b)
    tablolari_olustur(b)  # ikinci kez çalıştırmak da güvenli olmalı
    sutunlar = [s["name"] for s in b.execute("PRAGMA table_info(odunc)")]
    assert sutunlar.count("ceza_odendi") == 1
    kayit = b.execute("SELECT * FROM odunc").fetchone()
    # eski veri korundu; ödeme takibi öncesi cezalar ödenmiş sayılır
    assert kayit["ceza"] == 15 and kayit["ceza_odendi"] == 1
    assert b.execute("SELECT COUNT(*) FROM kullanicilar").fetchone()[0] == 0
    assert os_.uyenin_odenmemis_cezasi(b, 1) == 0
    with pytest.raises(ValueError):
        os_.ceza_ode(b, 1)                 # zaten ödenmiş sayılıyor
    b.close()
