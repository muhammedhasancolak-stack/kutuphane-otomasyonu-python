"""Veri katmanı: SQLite bağlantısı ve tabloların oluşturulması."""

import sqlite3
from pathlib import Path

# Veritabanı dosyası, bu dosyanın bulunduğu klasörde oluşur.
DB_YOLU = Path(__file__).parent / "kutuphane.db"


def baglanti_al(db_yolu=DB_YOLU):
    """Veritabanına bağlanır ve bağlantıyı döndürür.

    Testlerde db_yolu=":memory:" verilerek geçici (RAM'de) bir veritabanı kullanılabilir.
    """
    baglanti = sqlite3.connect(db_yolu)
    # Satırlara sütun adıyla erişebilmek için: satir["baslik"]
    baglanti.row_factory = sqlite3.Row
    # SQLite'ta yabancı anahtar kontrolü varsayılan olarak kapalıdır, açıyoruz.
    baglanti.execute("PRAGMA foreign_keys = ON")
    return baglanti


def tablolari_olustur(baglanti):
    """Tablolar yoksa oluşturur. Tekrar çalıştırmak güvenlidir."""
    baglanti.executescript(
        """
        CREATE TABLE IF NOT EXISTS kitaplar (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            isbn         TEXT UNIQUE,
            baslik       TEXT NOT NULL,
            yazar        TEXT NOT NULL,
            tur          TEXT,
            yil          INTEGER,
            aciklama     TEXT,
            toplam_adet  INTEGER NOT NULL DEFAULT 1 CHECK (toplam_adet >= 0),
            mevcut_adet  INTEGER NOT NULL DEFAULT 1
                         CHECK (mevcut_adet >= 0 AND mevcut_adet <= toplam_adet)
        );

        CREATE TABLE IF NOT EXISTS uyeler (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            ad            TEXT NOT NULL,
            soyad         TEXT NOT NULL,
            telefon       TEXT,
            eposta        TEXT UNIQUE,
            kayit_tarihi  TEXT NOT NULL DEFAULT (date('now'))
        );

        CREATE TABLE IF NOT EXISTS odunc (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            kitap_id        INTEGER NOT NULL REFERENCES kitaplar(id),
            uye_id          INTEGER NOT NULL REFERENCES uyeler(id),
            verilis_tarihi  TEXT NOT NULL,
            son_teslim      TEXT NOT NULL,
            iade_tarihi     TEXT,              -- NULL ise kitap henüz iade edilmedi
            ceza            REAL NOT NULL DEFAULT 0
        );
        """
    )
    baglanti.commit()


if __name__ == "__main__":
    # Dosya doğrudan çalıştırılırsa: tabloları oluştur ve listele.
    with baglanti_al() as b:
        tablolari_olustur(b)
        tablolar = b.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        print("Oluşan tablolar:", [t["name"] for t in tablolar])
