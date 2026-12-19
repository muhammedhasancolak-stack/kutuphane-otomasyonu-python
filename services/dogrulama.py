"""Servislerin ortak giriş kontrolleri.

Web formları her değeri metin olarak gönderir ("1950", "", " 3 "). Bu fonksiyonlar
değerleri doğru türe çevirir; çevrilemiyorsa ya da kurala uymuyorsa Türkçe mesajlı
ValueError fırlatır. Böylece arayüz ne olursa olsun hata mesajı aynı ve anlaşılır kalır.
"""

import re
from datetime import date


def metin(deger):
    """Baştaki/sondaki boşlukları atar; boş metni None yapar."""
    if deger is None:
        return None
    deger = str(deger).strip()
    return deger or None


def tam_sayi(deger, alan, en_az=None, en_cok=None, bos_olabilir=False):
    """Değeri tam sayıya çevirir. Örnek: tam_sayi("3", "Adet", en_az=1) → 3"""
    if deger is None or (isinstance(deger, str) and deger.strip() == ""):
        if bos_olabilir:
            return None
        raise ValueError(f"{alan} boş bırakılamaz.")
    if isinstance(deger, bool):
        raise ValueError(f"{alan} bir tam sayı olmalı.")
    try:
        sayi = int(str(deger).strip()) if not isinstance(deger, int) else deger
    except ValueError:
        raise ValueError(f"{alan} bir tam sayı olmalı.") from None
    if en_az is not None and sayi < en_az:
        raise ValueError(f"{alan} en az {en_az} olmalı.")
    if en_cok is not None and sayi > en_cok:
        raise ValueError(f"{alan} en fazla {en_cok} olabilir.")
    return sayi


def yayin_yili(deger):
    """Boş olabilir; doluysa 1 ile gelecek yıl arasında bir tam sayı olmalı."""
    return tam_sayi(deger, "Yıl", en_az=1, en_cok=date.today().year + 1, bos_olabilir=True)


def telefon(deger):
    """Boş olabilir; doluysa rakam, boşluk, +, -, ( ) içerebilir ve 10-13 rakam olmalı."""
    deger = metin(deger)
    if deger is None:
        return None
    rakamlar = re.sub(r"\D", "", deger)
    if not re.fullmatch(r"[\d\s+\-()]+", deger) or not 10 <= len(rakamlar) <= 13:
        raise ValueError(f"Geçersiz telefon numarası: {deger}")
    return deger
