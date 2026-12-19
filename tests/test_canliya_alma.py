"""Canlı sunucu hazırlığı: wsgi.py açılışı ve şifre sıfırlama.

wsgi.py içe aktarıldığında hemen çalıştığı için ayrı bir Python sürecinde denenir;
veritabanı yolu ortam değişkeniyle geçici bir dosyaya yönlendirilir (gerçek veriye dokunmaz).
"""

import os
import subprocess
import sys
from pathlib import Path

import pytest

from database import baglanti_al
from seed import DEMO_HESAPLAR
from services import hesap_servis

KOK = Path(__file__).resolve().parent.parent


def _wsgi_calistir(db_yolu, **ek):
    ortam = {**os.environ, "KUTUPHANE_VERITABANI": str(db_yolu),
             "KUTUPHANE_GIZLI_ANAHTAR": "test-anahtari", **ek}
    for anahtar in ("KUTUPHANE_YONETICI_SIFRE", "KUTUPHANE_UYE_SIFRE"):
        if anahtar not in ek:
            ortam.pop(anahtar, None)
    kod = "import wsgi; print(wsgi.app.config['VERITABANI'])"
    sonuc = subprocess.run([sys.executable, "-c", kod], cwd=KOK, env=ortam,
                           capture_output=True, text=True, timeout=120)
    assert sonuc.returncode == 0, sonuc.stderr
    return sonuc.stdout.strip()


def test_bos_veritabaninda_ornek_veri_yuklenir(tmp_path):
    yol = tmp_path / "canli.db"
    assert _wsgi_calistir(yol) == str(yol)
    b = baglanti_al(str(yol))
    assert b.execute("SELECT COUNT(*) FROM kitaplar").fetchone()[0] == 40
    assert b.execute("SELECT COUNT(*) FROM kullanicilar").fetchone()[0] == 2
    b.close()


def test_dolu_veritabanina_dokunulmaz(tmp_path):
    yol = tmp_path / "canli.db"
    _wsgi_calistir(yol)
    b = baglanti_al(str(yol))
    b.execute("DELETE FROM odunc WHERE iade_tarihi IS NOT NULL")
    b.commit()
    kalan = b.execute("SELECT COUNT(*) FROM odunc").fetchone()[0]
    b.close()
    _wsgi_calistir(yol)                       # ikinci açılış: örnek veri yeniden yüklenmemeli
    b = baglanti_al(str(yol))
    assert b.execute("SELECT COUNT(*) FROM odunc").fetchone()[0] == kalan
    b.close()


def test_ortam_degiskeniyle_demo_sifreleri_degisir(tmp_path):
    yol = tmp_path / "canli.db"
    _wsgi_calistir(yol, KUTUPHANE_YONETICI_SIFRE="gizli-yonetici", KUTUPHANE_UYE_SIFRE="gizli-uye")
    b = baglanti_al(str(yol))
    for kullanici_adi, demo_sifre, rol, _ in DEMO_HESAPLAR:
        yeni = "gizli-yonetici" if rol == "yonetici" else "gizli-uye"
        assert hesap_servis.giris_dogrula(b, kullanici_adi, demo_sifre) is None
        assert hesap_servis.giris_dogrula(b, kullanici_adi, yeni) is not None
    b.close()


def test_sifre_sifirla(dolu_db):
    kullanici_adi, eski, _, _ = DEMO_HESAPLAR[0]
    hesap_servis.sifre_sifirla(dolu_db, kullanici_adi, "yepyeni-sifre")
    assert hesap_servis.giris_dogrula(dolu_db, kullanici_adi, eski) is None
    assert hesap_servis.giris_dogrula(dolu_db, kullanici_adi, "yepyeni-sifre") is not None
    with pytest.raises(ValueError, match="en az"):
        hesap_servis.sifre_sifirla(dolu_db, kullanici_adi, "kisa")
    with pytest.raises(ValueError, match="bulunamadı"):
        hesap_servis.sifre_sifirla(dolu_db, "olmayan", "yepyeni-sifre")
