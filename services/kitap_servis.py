"""Kitap işlemleri: ekle, getir, listele, ara, güncelle, sil.

Kural ihlallerinde ValueError fırlatılır; mesajı arayüzde doğrudan gösterilebilir.
"""

from database import tr_kucuk
from services import dogrulama

# Güncellemede değiştirilmesine izin verilen alanlar.
# (Bilinmeyen alan adlarını SQL'e koymamak için beyaz liste kullanıyoruz.)
GUNCELLENEBILIR_ALANLAR = {"isbn", "baslik", "yazar", "tur", "yil", "aciklama", "toplam_adet"}


def _bos_mu(deger):
    return deger is None or str(deger).strip() == ""


def kitap_ekle(baglanti, baslik, yazar, tur=None, yil=None, aciklama=None, adet=1, isbn=None):
    """Yeni kitap ekler ve id'sini döndürür.

    Değerler metin olarak da gelebilir (web formu): "1950" → 1950, "" → None.
    """
    if _bos_mu(baslik) or _bos_mu(yazar):
        raise ValueError("Başlık ve yazar boş bırakılamaz.")
    adet = dogrulama.tam_sayi(adet, "Adet", en_az=1)
    yil = dogrulama.yayin_yili(yil)
    tur, aciklama, isbn = dogrulama.metin(tur), dogrulama.metin(aciklama), dogrulama.metin(isbn)
    if isbn and baglanti.execute("SELECT 1 FROM kitaplar WHERE isbn = ?", (isbn,)).fetchone():
        raise ValueError(f"Bu ISBN zaten kayıtlı: {isbn}")

    imlec = baglanti.execute(
        """INSERT INTO kitaplar (isbn, baslik, yazar, tur, yil, aciklama, toplam_adet, mevcut_adet)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (isbn, str(baslik).strip(), str(yazar).strip(), tur, yil, aciklama, adet, adet),
    )
    baglanti.commit()
    return imlec.lastrowid


def kitap_getir(baglanti, kitap_id):
    """Kitabı döndürür; yoksa None."""
    return baglanti.execute("SELECT * FROM kitaplar WHERE id = ?", (kitap_id,)).fetchone()


def kitaplari_listele(baglanti):
    return baglanti.execute("SELECT * FROM kitaplar ORDER BY baslik COLLATE TURKCE").fetchall()


def kitap_ara(baglanti, metin):
    """Başlık, yazar, tür veya ISBN içinde arar (Türkçe büyük/küçük harf duyarsız)."""
    aranan = f"%{tr_kucuk(metin.strip())}%"
    return baglanti.execute(
        """SELECT * FROM kitaplar
           WHERE tr_kucuk(baslik) LIKE ? OR tr_kucuk(yazar) LIKE ?
              OR tr_kucuk(tur) LIKE ? OR tr_kucuk(isbn) LIKE ?
           ORDER BY baslik COLLATE TURKCE""",
        (aranan, aranan, aranan, aranan),
    ).fetchall()


def kitap_guncelle(baglanti, kitap_id, **alanlar):
    """Verilen alanları günceller. Örnek: kitap_guncelle(b, 3, yil=1950, toplam_adet=4)"""
    kitap = kitap_getir(baglanti, kitap_id)
    if kitap is None:
        raise ValueError("Kitap bulunamadı.")

    bilinmeyen = set(alanlar) - GUNCELLENEBILIR_ALANLAR
    if bilinmeyen:
        raise ValueError(f"Bu alanlar güncellenemez: {', '.join(sorted(bilinmeyen))}")
    for alan in ("baslik", "yazar"):
        if alan in alanlar:
            if _bos_mu(alanlar[alan]):
                raise ValueError("Başlık ve yazar boş bırakılamaz.")
            alanlar[alan] = str(alanlar[alan]).strip()
    for alan in ("tur", "aciklama", "isbn"):
        if alan in alanlar:
            alanlar[alan] = dogrulama.metin(alanlar[alan])
    if "yil" in alanlar:
        alanlar["yil"] = dogrulama.yayin_yili(alanlar["yil"])
    if "toplam_adet" in alanlar:
        alanlar["toplam_adet"] = dogrulama.tam_sayi(alanlar["toplam_adet"], "Toplam adet", en_az=1)
    if alanlar.get("isbn"):
        ayni = baglanti.execute(
            "SELECT 1 FROM kitaplar WHERE isbn = ? AND id != ?", (alanlar["isbn"], kitap_id)
        ).fetchone()
        if ayni:
            raise ValueError(f"Bu ISBN zaten kayıtlı: {alanlar['isbn']}")

    # Toplam adet değişirse rafta duran adet de aynı oranda değişmeli.
    if "toplam_adet" in alanlar:
        uyedeki = kitap["toplam_adet"] - kitap["mevcut_adet"]
        yeni_toplam = alanlar["toplam_adet"]
        if yeni_toplam < max(uyedeki, 1):
            raise ValueError(
                f"Toplam adet {max(uyedeki, 1)}'den az olamaz (şu an {uyedeki} kopya üyelerde)."
            )
        alanlar["mevcut_adet"] = yeni_toplam - uyedeki

    if not alanlar:
        return
    set_kismi = ", ".join(f"{alan} = ?" for alan in alanlar)
    baglanti.execute(
        f"UPDATE kitaplar SET {set_kismi} WHERE id = ?", (*alanlar.values(), kitap_id)
    )
    baglanti.commit()


def kitap_sil(baglanti, kitap_id):
    """Kitabı siler. Ödünç geçmişi olan kitap, kayıtlar bozulmasın diye silinemez."""
    if kitap_getir(baglanti, kitap_id) is None:
        raise ValueError("Kitap bulunamadı.")

    uyede = baglanti.execute(
        "SELECT COUNT(*) FROM odunc WHERE kitap_id = ? AND iade_tarihi IS NULL", (kitap_id,)
    ).fetchone()[0]
    if uyede:
        raise ValueError("Bu kitap şu an bir üyede, silinemez.")
    gecmis = baglanti.execute(
        "SELECT COUNT(*) FROM odunc WHERE kitap_id = ?", (kitap_id,)
    ).fetchone()[0]
    if gecmis:
        raise ValueError("Bu kitabın ödünç geçmişi var, silinemez.")

    baglanti.execute("DELETE FROM kitaplar WHERE id = ?", (kitap_id,))
    baglanti.commit()
