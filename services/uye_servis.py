"""Üye işlemleri: ekle, getir, listele, ara, güncelle, sil.

Kural ihlallerinde ValueError fırlatılır; mesajı arayüzde doğrudan gösterilebilir.
"""

from datetime import date

from database import tr_kucuk
from services import dogrulama

GUNCELLENEBILIR_ALANLAR = {"ad", "soyad", "telefon", "eposta"}


def _bos_mu(deger):
    return deger is None or str(deger).strip() == ""


def _eposta_kontrol(baglanti, eposta, haric_id=None):
    """E-posta biçimini ve başka üyede kayıtlı olup olmadığını kontrol eder."""
    if _bos_mu(eposta):
        return
    if "@" not in eposta or "." not in eposta.split("@")[-1]:
        raise ValueError(f"Geçersiz e-posta adresi: {eposta}")
    ayni = baglanti.execute(
        "SELECT 1 FROM uyeler WHERE eposta = ? AND id IS NOT ?", (eposta, haric_id)
    ).fetchone()
    if ayni:
        raise ValueError(f"Bu e-posta başka bir üyede kayıtlı: {eposta}")


def uye_ekle(baglanti, ad, soyad, telefon=None, eposta=None):
    """Yeni üye ekler ve id'sini döndürür. Kayıt tarihi otomatik olarak bugündür."""
    if _bos_mu(ad) or _bos_mu(soyad):
        raise ValueError("Ad ve soyad boş bırakılamaz.")
    eposta = dogrulama.metin(eposta)
    _eposta_kontrol(baglanti, eposta)
    telefon = dogrulama.telefon(telefon)

    # Kayıt tarihi bilgisayarın yerel tarihiyle yazılır. (SQLite'ın date('now')
    # fonksiyonu UTC kullanır; Türkiye'de gece 00:00-03:00 arası bir gün geri kalırdı.)
    imlec = baglanti.execute(
        "INSERT INTO uyeler (ad, soyad, telefon, eposta, kayit_tarihi) VALUES (?, ?, ?, ?, ?)",
        (str(ad).strip(), str(soyad).strip(), telefon, eposta, date.today().isoformat()),
    )
    baglanti.commit()
    return imlec.lastrowid


def uye_getir(baglanti, uye_id):
    """Üyeyi döndürür; yoksa None."""
    return baglanti.execute("SELECT * FROM uyeler WHERE id = ?", (uye_id,)).fetchone()


def uyeleri_listele(baglanti):
    return baglanti.execute("SELECT * FROM uyeler ORDER BY ad COLLATE TURKCE, soyad COLLATE TURKCE").fetchall()


def uye_ara(baglanti, metin):
    """Ad, soyad, ad+soyad, telefon veya e-posta içinde arar (Türkçe harf duyarsız)."""
    aranan = f"%{tr_kucuk(metin.strip())}%"
    return baglanti.execute(
        """SELECT * FROM uyeler
           WHERE tr_kucuk(ad || ' ' || soyad) LIKE ?
              OR tr_kucuk(telefon) LIKE ? OR tr_kucuk(eposta) LIKE ?
           ORDER BY ad COLLATE TURKCE, soyad COLLATE TURKCE""",
        (aranan, aranan, aranan),
    ).fetchall()


def uye_guncelle(baglanti, uye_id, **alanlar):
    """Verilen alanları günceller. Örnek: uye_guncelle(b, 2, telefon="0555 111 22 33")"""
    if uye_getir(baglanti, uye_id) is None:
        raise ValueError("Üye bulunamadı.")

    bilinmeyen = set(alanlar) - GUNCELLENEBILIR_ALANLAR
    if bilinmeyen:
        raise ValueError(f"Bu alanlar güncellenemez: {', '.join(sorted(bilinmeyen))}")
    for alan in ("ad", "soyad"):
        if alan in alanlar:
            if _bos_mu(alanlar[alan]):
                raise ValueError("Ad ve soyad boş bırakılamaz.")
            alanlar[alan] = str(alanlar[alan]).strip()
    if "eposta" in alanlar:
        alanlar["eposta"] = dogrulama.metin(alanlar["eposta"])
        _eposta_kontrol(baglanti, alanlar["eposta"], haric_id=uye_id)
    if "telefon" in alanlar:
        alanlar["telefon"] = dogrulama.telefon(alanlar["telefon"])

    if not alanlar:
        return
    set_kismi = ", ".join(f"{alan} = ?" for alan in alanlar)
    baglanti.execute(
        f"UPDATE uyeler SET {set_kismi} WHERE id = ?", (*alanlar.values(), uye_id)
    )
    baglanti.commit()


def uye_sil(baglanti, uye_id):
    """Üyeyi siler. Ödünç geçmişi olan üye, kayıtlar bozulmasın diye silinemez."""
    if uye_getir(baglanti, uye_id) is None:
        raise ValueError("Üye bulunamadı.")

    uyedeki = baglanti.execute(
        "SELECT COUNT(*) FROM odunc WHERE uye_id = ? AND iade_tarihi IS NULL", (uye_id,)
    ).fetchone()[0]
    if uyedeki:
        raise ValueError(f"Üyenin iade etmediği {uyedeki} kitap var, silinemez.")
    gecmis = baglanti.execute(
        "SELECT COUNT(*) FROM odunc WHERE uye_id = ?", (uye_id,)
    ).fetchone()[0]
    if gecmis:
        raise ValueError("Bu üyenin ödünç geçmişi var, silinemez.")
    hesap = baglanti.execute(
        "SELECT kullanici_adi FROM kullanicilar WHERE uye_id = ?", (uye_id,)
    ).fetchone()
    if hesap:
        raise ValueError(
            f"Bu üyenin giriş hesabı var ({hesap['kullanici_adi']}), silinemez. "
            "Önce hesabın kaldırılması gerekiyor."
        )

    baglanti.execute("DELETE FROM uyeler WHERE id = ?", (uye_id,))
    baglanti.commit()
