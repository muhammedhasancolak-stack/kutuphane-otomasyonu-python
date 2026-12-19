"""Giriş hesapları: hesap oluşturma, giriş doğrulama, parola değiştirme.

Parolalar asla düz metin olarak saklanmaz; werkzeug ile tek yönlü özet (hash) alınır.
Hesap döndüren fonksiyonlar parola özetini (sifre_hash) DÖNDÜRMEZ.
Roller: 'yonetici' (tüm işlemler) ve 'uye' (bir üye kaydına bağlı, sadece kendi bilgileri).
Kural ihlallerinde Türkçe mesajlı ValueError fırlatılır.
"""

from datetime import date

from werkzeug.security import check_password_hash, generate_password_hash

from database import tr_kucuk

ROLLER = ("yonetici", "uye")
EN_KISA_SIFRE = 6

# Dışarıya verilen sütunlar (sifre_hash hariç)
_SUTUNLAR = "id, kullanici_adi, rol, uye_id, olusturma_tarihi"

# Olmayan kullanıcı adıyla girişte de bir parola kontrolü yapılır; böylece cevap süresinden
# "bu kullanıcı adı var mı" anlaşılamaz. Özet ilk ihtiyaçta bir kez hesaplanır.
_SAHTE_HASH = None


def _sahte_hash():
    global _SAHTE_HASH
    if _SAHTE_HASH is None:
        _SAHTE_HASH = generate_password_hash("olmayan-kullanici-icin-sahte-parola")
    return _SAHTE_HASH


def _kullanici_adi(deger):
    """Kullanıcı adını sadeleştirir: baştaki/sondaki boşluklar atılır, Türkçe küçük harfe çevrilir."""
    if deger is None:
        return ""
    return tr_kucuk(str(deger).strip())


def _sifre_kontrol(sifre):
    if sifre is None or len(str(sifre)) < EN_KISA_SIFRE:
        raise ValueError(f"Şifre en az {EN_KISA_SIFRE} karakter olmalı.")


def hesap_olustur(baglanti, kullanici_adi, sifre, rol, uye_id=None):
    """Yeni giriş hesabı oluşturur ve id'sini döndürür."""
    kullanici_adi = _kullanici_adi(kullanici_adi)
    if not kullanici_adi:
        raise ValueError("Kullanıcı adı boş bırakılamaz.")
    if any(harf.isspace() for harf in kullanici_adi):
        raise ValueError("Kullanıcı adında boşluk olamaz.")
    if baglanti.execute(
        "SELECT 1 FROM kullanicilar WHERE kullanici_adi = ?", (kullanici_adi,)
    ).fetchone():
        raise ValueError(f"Bu kullanıcı adı zaten kullanılıyor: {kullanici_adi}")
    _sifre_kontrol(sifre)
    if rol not in ROLLER:
        raise ValueError("Geçersiz rol. Rol 'yonetici' ya da 'uye' olmalı.")

    if rol == "uye":
        if uye_id in (None, ""):
            raise ValueError("Üye hesabı için bir üye seçilmelidir.")
        try:
            uye_id = int(uye_id)
        except (TypeError, ValueError):
            raise ValueError("Geçersiz üye numarası.") from None
        if baglanti.execute("SELECT 1 FROM uyeler WHERE id = ?", (uye_id,)).fetchone() is None:
            raise ValueError("Üye bulunamadı.")
    elif uye_id not in (None, ""):
        raise ValueError("Yönetici hesabı bir üyeye bağlanamaz.")
    else:
        uye_id = None

    imlec = baglanti.execute(
        """INSERT INTO kullanicilar (kullanici_adi, sifre_hash, rol, uye_id, olusturma_tarihi)
           VALUES (?, ?, ?, ?, ?)""",
        (kullanici_adi, generate_password_hash(str(sifre)), rol, uye_id,
         date.today().isoformat()),  # yerel tarih (date('now') UTC'dir)
    )
    baglanti.commit()
    return imlec.lastrowid


def giris_dogrula(baglanti, kullanici_adi, sifre):
    """Kullanıcı adı ve şifre doğruysa hesabı (sifre_hash olmadan) döndürür, değilse None."""
    satir = baglanti.execute(
        "SELECT id, sifre_hash FROM kullanicilar WHERE kullanici_adi = ?",
        (_kullanici_adi(kullanici_adi),),
    ).fetchone()
    sifre = "" if sifre is None else str(sifre)
    if satir is None:
        check_password_hash(_sahte_hash(), sifre)  # süre farkı oluşmasın diye
        return None
    if not check_password_hash(satir["sifre_hash"], sifre):
        return None
    return hesap_getir(baglanti, satir["id"])


def hesap_getir(baglanti, hesap_id):
    """Hesabı döndürür (sifre_hash olmadan); yoksa None."""
    return baglanti.execute(
        f"SELECT {_SUTUNLAR} FROM kullanicilar WHERE id = ?", (hesap_id,)
    ).fetchone()


def hesaplari_listele(baglanti):
    """Tüm hesaplar (sifre_hash olmadan), kullanıcı adına göre."""
    return baglanti.execute(
        f"SELECT {_SUTUNLAR} FROM kullanicilar ORDER BY kullanici_adi COLLATE TURKCE"
    ).fetchall()


def sifre_degistir(baglanti, hesap_id, eski, yeni):
    """Eski şifre doğruysa şifreyi değiştirir."""
    satir = baglanti.execute(
        "SELECT sifre_hash FROM kullanicilar WHERE id = ?", (hesap_id,)
    ).fetchone()
    if satir is None:
        raise ValueError("Hesap bulunamadı.")
    if not check_password_hash(satir["sifre_hash"], "" if eski is None else str(eski)):
        raise ValueError("Mevcut şifre yanlış.")
    _sifre_kontrol(yeni)
    baglanti.execute(
        "UPDATE kullanicilar SET sifre_hash = ? WHERE id = ?",
        (generate_password_hash(str(yeni)), hesap_id),
    )
    baglanti.commit()


def sifre_sifirla(baglanti, kullanici_adi, yeni):
    """Eski şifreyi sormadan şifreyi değiştirir (yönetici işlemi / sunucu kurulumu için).

    Örnek: canlı sunucuda demo hesapların şifreleri ortam değişkeninden gelen değerle
    değiştirilir (bkz. wsgi.py). Hesap yoksa ValueError.
    """
    _sifre_kontrol(yeni)
    imlec = baglanti.execute(
        "UPDATE kullanicilar SET sifre_hash = ? WHERE kullanici_adi = ?",
        (generate_password_hash(str(yeni)), _kullanici_adi(kullanici_adi)),
    )
    if imlec.rowcount == 0:
        raise ValueError(f"Hesap bulunamadı: {kullanici_adi}")
    baglanti.commit()
