"""Canlı sunucu giriş noktası (ör. Render): gunicorn --preload wsgi:app

Yerelde kullanılmaz; yerel çalıştırma için web_baslat.py var.

Sunucu açılırken:
1. Tablolar yoksa oluşturulur. Veritabanı boşsa örnek veri ve demo hesaplar yüklenir.
   (Ücretsiz sunucularda disk kalıcı değildir; sunucu yeniden başlayınca veriler örnek
   veriye döner. Gösterim için bu yeterlidir.)
2. Ortam değişkenleri verilmişse demo hesapların şifreleri değiştirilir. Böylece herkese
   açık sitede README'deki demo şifreler geçerli olmaz:
     KUTUPHANE_YONETICI_SIFRE  → "yonetici" hesabının şifresi
     KUTUPHANE_UYE_SIFRE       → "ayse" (demo üye) hesabının şifresi
3. Oturum anahtarı KUTUPHANE_GIZLI_ANAHTAR ortam değişkeninden okunur (web/__init__.py).
İsteğe bağlı: KUTUPHANE_VERITABANI ile veritabanı dosyasının yolu değiştirilebilir.

--preload: bu dosya, sunucu işçileri (worker) çoğalmadan önce bir kez çalışır; örnek veri
iki kez yüklenmeye çalışılmaz.
"""

import os

from database import DB_YOLU, baglanti_al, tablolari_olustur
from seed import DEMO_HESAPLAR, veri_yukle
from services import hesap_servis
from web import create_app

VERITABANI = os.environ.get("KUTUPHANE_VERITABANI", str(DB_YOLU))


def _hazirla():
    b = baglanti_al(VERITABANI)
    try:
        tablolari_olustur(b)
        if b.execute("SELECT COUNT(*) FROM kitaplar").fetchone()[0] == 0:
            veri_yukle(b)
        degiskenler = {"yonetici": "KUTUPHANE_YONETICI_SIFRE", "uye": "KUTUPHANE_UYE_SIFRE"}
        for kullanici_adi, _sifre, rol, _eposta in DEMO_HESAPLAR:
            yeni = os.environ.get(degiskenler[rol])
            if yeni:
                hesap_servis.sifre_sifirla(b, kullanici_adi, yeni)
    finally:
        b.close()


_hazirla()
app = create_app({"VERITABANI": VERITABANI})
