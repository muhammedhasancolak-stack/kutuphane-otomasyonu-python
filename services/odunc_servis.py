"""Ödünç işlemleri: ödünç verme, iade alma, gecikme takibi ve ceza hesabı.

Kural ihlallerinde ValueError fırlatılır; mesajı arayüzde doğrudan gösterilebilir.
Tarih alan fonksiyonlar `bugun` parametresi alır; verilmezse bugünün tarihi kullanılır.
(Testlerde belirli bir günü denemek için bugun=date(2026, 12, 1) gibi verilir.)
"""

from datetime import date, timedelta

# --- Kütüphane kuralları (tek yerden değiştirilebilir) ---
ODUNC_SURESI_GUN = 14   # Kitap kaç gün ödünç verilir
GUNLUK_CEZA = 5.0       # Gecikilen her gün için ceza (TL)
MAKS_KITAP = 3          # Bir üyenin aynı anda elinde tutabileceği en fazla kitap


def _tarih(deger):
    """'YYYY-MM-DD' metnini ya da date nesnesini date nesnesine çevirir."""
    if deger is None:
        return date.today()
    if isinstance(deger, date):
        return deger
    return date.fromisoformat(deger)


def _tl(tutar):
    """1234.5 → '1.234,50 TL' (hata mesajlarında Türkçe para biçimi)."""
    metin = f"{float(tutar):,.2f}"
    return metin.replace(",", "X").replace(".", ",").replace("X", ".") + " TL"


def ceza_hesapla(son_teslim, iade_tarihi):
    """Gecikilen gün sayısı x günlük ceza. Son gün dahil zamanında iadede 0 döner."""
    gecikme = (_tarih(iade_tarihi) - _tarih(son_teslim)).days
    return max(0, gecikme) * GUNLUK_CEZA


def odunc_ver(baglanti, kitap_id, uye_id, bugun=None):
    """Kitabı üyeye ödünç verir ve ödünç kaydının id'sini döndürür.

    Kontroller (docs/akis-diyagramlari.md, 2. akış):
    üye var mı, kitap var mı ve rafta mı, üyenin gecikmiş kitabı var mı,
    ödenmemiş cezası var mı, üye kitap sınırına ulaştı mı, aynı kitap zaten üyede mi.
    """
    bugun = _tarih(bugun)

    if baglanti.execute("SELECT 1 FROM uyeler WHERE id = ?", (uye_id,)).fetchone() is None:
        raise ValueError("Üye bulunamadı. Önce üye kaydı oluşturun.")

    kitap = baglanti.execute(
        "SELECT baslik, mevcut_adet FROM kitaplar WHERE id = ?", (kitap_id,)
    ).fetchone()
    if kitap is None:
        raise ValueError("Kitap bulunamadı.")
    if kitap["mevcut_adet"] < 1:
        raise ValueError(f"'{kitap['baslik']}' şu an rafta yok, ödünç verilemez.")

    geciken = uyenin_geciken_kitaplari(baglanti, uye_id, bugun)
    if geciken:
        raise ValueError(
            f"Üyenin gecikmiş {len(geciken)} kitabı var. Önce iade etmesi gerekiyor."
        )

    borc = uyenin_odenmemis_cezasi(baglanti, uye_id)
    if borc > 0:
        raise ValueError(
            f"Üyenin ödenmemiş {_tl(borc)} cezası var. Önce cezanın ödenmesi gerekiyor."
        )

    elindeki = uyenin_elindeki_kitaplar(baglanti, uye_id)
    if len(elindeki) >= MAKS_KITAP:
        raise ValueError(f"Üye aynı anda en fazla {MAKS_KITAP} kitap alabilir.")
    if any(k["kitap_id"] == kitap_id for k in elindeki):
        raise ValueError("Bu kitap zaten üyede. Aynı kitap iade edilmeden tekrar verilemez.")

    son_teslim = bugun + timedelta(days=ODUNC_SURESI_GUN)
    imlec = baglanti.execute(
        "INSERT INTO odunc (kitap_id, uye_id, verilis_tarihi, son_teslim) VALUES (?, ?, ?, ?)",
        (kitap_id, uye_id, bugun.isoformat(), son_teslim.isoformat()),
    )
    baglanti.execute(
        "UPDATE kitaplar SET mevcut_adet = mevcut_adet - 1 WHERE id = ?", (kitap_id,)
    )
    baglanti.commit()
    return imlec.lastrowid


def iade_al(baglanti, odunc_id, bugun=None):
    """Ödünç kaydını kapatır, gecikme varsa cezayı kaydeder, kitabı rafa geri koyar.

    Hesaplanan cezayı (TL) döndürür; zamanında iadede 0.
    Ceza ödenmemiş olarak yazılır; ödendiğinde ceza_ode() ile işaretlenir.
    """
    bugun = _tarih(bugun)

    kayit = baglanti.execute("SELECT * FROM odunc WHERE id = ?", (odunc_id,)).fetchone()
    if kayit is None:
        raise ValueError("Ödünç kaydı bulunamadı.")
    if kayit["iade_tarihi"] is not None:
        raise ValueError("Bu kitap zaten iade edilmiş.")
    if bugun < _tarih(kayit["verilis_tarihi"]):
        raise ValueError("İade tarihi, veriliş tarihinden önce olamaz.")

    ceza = ceza_hesapla(kayit["son_teslim"], bugun)
    baglanti.execute(
        "UPDATE odunc SET iade_tarihi = ?, ceza = ? WHERE id = ?",
        (bugun.isoformat(), ceza, odunc_id),
    )
    baglanti.execute(
        "UPDATE kitaplar SET mevcut_adet = mevcut_adet + 1 WHERE id = ?", (kayit["kitap_id"],)
    )
    baglanti.commit()
    return ceza


# --- Ceza ödeme ---


def ceza_ode(baglanti, odunc_id):
    """Ödünç kaydındaki gecikme cezasını ödenmiş olarak işaretler; ödenen tutarı döndürür."""
    kayit = baglanti.execute(
        "SELECT ceza, ceza_odendi FROM odunc WHERE id = ?", (odunc_id,)
    ).fetchone()
    if kayit is None:
        raise ValueError("Ödünç kaydı bulunamadı.")
    if kayit["ceza"] <= 0:
        raise ValueError("Bu kayıtta ödenecek ceza yok.")
    if kayit["ceza_odendi"]:
        raise ValueError("Bu ceza zaten ödenmiş.")

    baglanti.execute("UPDATE odunc SET ceza_odendi = 1 WHERE id = ?", (odunc_id,))
    baglanti.commit()
    return kayit["ceza"]


def uyenin_odenmemis_cezasi(baglanti, uye_id):
    """Üyenin iade sırasında yazılmış ama henüz ödenmemiş cezalarının toplamı (TL)."""
    toplam = baglanti.execute(
        "SELECT COALESCE(SUM(ceza), 0) FROM odunc WHERE uye_id = ? AND ceza > 0 AND ceza_odendi = 0",
        (uye_id,),
    ).fetchone()[0]
    return float(toplam)


def odenmemis_cezalar(baglanti):
    """Ödenmemiş cezalı tüm kayıtlar, kitap ve üye adlarıyla (en eski iade önce)."""
    return baglanti.execute(
        _DETAYLI_SORGU
        + " WHERE o.ceza > 0 AND o.ceza_odendi = 0 ORDER BY o.iade_tarihi, o.id"
    ).fetchall()


# --- Listeleme ---
# Liste fonksiyonları, ekranda göstermek için kitap ve üye adlarını da getirir.

_DETAYLI_SORGU = """
    SELECT o.*, k.baslik, k.yazar, u.ad, u.soyad
    FROM odunc o
    JOIN kitaplar k ON k.id = o.kitap_id
    JOIN uyeler u ON u.id = o.uye_id
"""


def odunc_getir(baglanti, odunc_id):
    """Ödünç kaydını kitap ve üye bilgisiyle döndürür; yoksa None."""
    return baglanti.execute(_DETAYLI_SORGU + " WHERE o.id = ?", (odunc_id,)).fetchone()


def aktif_oduncler(baglanti):
    """Henüz iade edilmemiş tüm kayıtlar (teslim tarihi yaklaşan önce)."""
    return baglanti.execute(
        _DETAYLI_SORGU + " WHERE o.iade_tarihi IS NULL ORDER BY o.son_teslim, o.id"
    ).fetchall()


def geciken_oduncler(baglanti, bugun=None):
    """Son teslim tarihi geçmiş ve hâlâ iade edilmemiş kayıtlar (en çok geciken önce)."""
    return baglanti.execute(
        _DETAYLI_SORGU
        + " WHERE o.iade_tarihi IS NULL AND o.son_teslim < ? ORDER BY o.son_teslim, o.id",
        (_tarih(bugun).isoformat(),),
    ).fetchall()


def uyenin_elindeki_kitaplar(baglanti, uye_id):
    """Üyenin henüz iade etmediği kayıtlar."""
    return baglanti.execute(
        _DETAYLI_SORGU + " WHERE o.uye_id = ? AND o.iade_tarihi IS NULL ORDER BY o.son_teslim",
        (uye_id,),
    ).fetchall()


def uyenin_geciken_kitaplari(baglanti, uye_id, bugun=None):
    """Üyenin teslim tarihi geçmiş ve iade etmediği kayıtlar."""
    return [k for k in geciken_oduncler(baglanti, bugun) if k["uye_id"] == uye_id]


def uye_gecmisi(baglanti, uye_id):
    """Üyenin tüm ödünç kayıtları (en yeni önce)."""
    return baglanti.execute(
        _DETAYLI_SORGU + " WHERE o.uye_id = ? ORDER BY o.verilis_tarihi DESC, o.id DESC",
        (uye_id,),
    ).fetchall()


def kitap_gecmisi(baglanti, kitap_id):
    """Kitabın tüm ödünç kayıtları, üye adlarıyla (eskiden yeniye; ödünç kartı için)."""
    return baglanti.execute(
        _DETAYLI_SORGU + " WHERE o.kitap_id = ? ORDER BY o.verilis_tarihi, o.id",
        (kitap_id,),
    ).fetchall()


def gecikme_gunu(kayit, bugun=None):
    """İade edilmemiş bir kaydın kaç gün geciktiği (gecikmemişse 0)."""
    return max(0, (_tarih(bugun) - _tarih(kayit["son_teslim"])).days)
