"""Veri katmanı: SQLite bağlantısı ve tabloların oluşturulması."""

import sqlite3
from pathlib import Path

# Veritabanı dosyası, bu dosyanın bulunduğu klasörde oluşur.
DB_YOLU = Path(__file__).parent / "kutuphane.db"


def tr_kucuk(metin):
    """Türkçe kurallarına göre küçük harfe çevirir.

    Python'un lower() metodu 'I' harfini 'i' yapar, oysa Türkçede 'ı' olmalı.
    SQLite'ın LIKE'ı da 'Ü'/'ü' gibi harflerde büyük-küçük farkını görmezden gelemez.
    """
    if metin is None:
        return None
    return str(metin).replace("İ", "i").replace("I", "ı").lower()


# Türk alfabesi sırası (q, w, x yabancı kelimeler için uygun yerlere eklendi).
_ALFABE = "abcçdefgğhıijklmnoöpqrsştuüvwxyz"
_SIRA = {harf: i for i, harf in enumerate(_ALFABE)}
# Şapkalı harfler, şapkasız halleriyle aynı sırada sayılır.
_SAPKASIZ = str.maketrans("âîû", "aiu")


def tr_sirala_anahtari(metin):
    """Türk alfabesine göre sıralama anahtarı.

    Örnek: sorted(basliklar, key=tr_sirala_anahtari)
    Rakam ve işaretler harflerden önce gelir; büyük/küçük harf farkı gözetilmez.
    """
    if metin is None:
        return ()
    anahtar = []
    for harf in tr_kucuk(metin).translate(_SAPKASIZ):
        if harf in _SIRA:
            anahtar.append(100 + _SIRA[harf])
        else:
            anahtar.append(ord(harf) if ord(harf) < 100 else 99)
    return tuple(anahtar)


def _turkce_karsilastir(a, b):
    """SQLite için Türkçe karşılaştırma: ORDER BY baslik COLLATE TURKCE"""
    ka, kb = tr_sirala_anahtari(a), tr_sirala_anahtari(b)
    return (ka > kb) - (ka < kb)


def baglanti_al(db_yolu=DB_YOLU):
    """Veritabanına bağlanır ve bağlantıyı döndürür.

    Testlerde db_yolu=":memory:" verilerek geçici (RAM'de) bir veritabanı kullanılabilir.
    """
    baglanti = sqlite3.connect(db_yolu)
    # Satırlara sütun adıyla erişebilmek için: satir["baslik"]
    baglanti.row_factory = sqlite3.Row
    # SQLite'ta yabancı anahtar kontrolü varsayılan olarak kapalıdır, açıyoruz.
    baglanti.execute("PRAGMA foreign_keys = ON")
    # SQL içinde tr_kucuk(baslik) şeklinde kullanılabilsin diye kaydediyoruz.
    baglanti.create_function("tr_kucuk", 1, tr_kucuk, deterministic=True)
    # SQLite'ın varsayılan sıralaması "Çalıkuşu"nu "Z"den sonraya koyar; Türkçe sıralama:
    baglanti.create_collation("TURKCE", _turkce_karsilastir)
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
            ceza            REAL NOT NULL DEFAULT 0,
            ceza_odendi     INTEGER NOT NULL DEFAULT 0  -- 1: gecikme cezası ödendi
        );

        -- Giriş hesapları. Parolalar düz değil, tek yönlü özet (hash) olarak saklanır.
        -- 'uye' rolündeki hesap bir üye kaydına bağlıdır; 'yonetici' hesabı bağlı değildir.
        CREATE TABLE IF NOT EXISTS kullanicilar (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            kullanici_adi     TEXT UNIQUE NOT NULL,
            sifre_hash        TEXT NOT NULL,
            rol               TEXT NOT NULL CHECK (rol IN ('yonetici', 'uye')),
            uye_id            INTEGER REFERENCES uyeler(id),
            olusturma_tarihi  TEXT NOT NULL DEFAULT (date('now'))
        );
        """
    )
    _eski_semayi_guncelle(baglanti)
    baglanti.commit()


def _eski_semayi_guncelle(baglanti):
    """Eski sürümle oluşturulmuş veritabanlarına sonradan eklenen sütunları ekler.

    CREATE TABLE IF NOT EXISTS var olan tabloya dokunmaz; bu yüzden yeni sütunlar
    burada ALTER TABLE ile eklenir.
    Ödeme takibi yokken yazılmış eski cezalar ödenmiş sayılır; yoksa o üyeler yeni
    kurala takılıp (ödenmemiş ceza) kitap alamaz hale gelirdi.
    """
    sutunlar = {s[1] for s in baglanti.execute("PRAGMA table_info(odunc)")}
    if "ceza_odendi" not in sutunlar:
        baglanti.execute(
            "ALTER TABLE odunc ADD COLUMN ceza_odendi INTEGER NOT NULL DEFAULT 0"
        )
        baglanti.execute("UPDATE odunc SET ceza_odendi = 1 WHERE ceza > 0")


if __name__ == "__main__":
    # Dosya doğrudan çalıştırılırsa: tabloları oluştur ve listele.
    with baglanti_al() as b:
        tablolari_olustur(b)
        tablolar = b.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
        print("Oluşan tablolar:", [t["name"] for t in tablolar])
