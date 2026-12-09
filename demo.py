"""Proje tanıtım demosu: şimdiye kadar yapılanları adım adım gösterir.

Çalıştırma:  python demo.py
Beklemesiz (hızlı) çalıştırma:  DEMO_HIZ=0 ortam değişkeniyle.

Servis demosu RAM'deki bir kopya üzerinde çalışır; gerçek kutuphane.db değişmez.
"""

import os
import subprocess
import sys
import time
from pathlib import Path

from database import baglanti_al, tablolari_olustur
from seed import veri_yukle
from services import kitap_servis as ks
from services import uye_servis as us

KOK = Path(__file__).parent
HIZ = float(os.environ.get("DEMO_HIZ", "1"))  # 0 = beklemeden çalış
PENCERE_BASLIGI = "Kutuphane Otomasyonu - Demo"

# Terminal renkleri (ANSI kodları)
SIFIRLA, KALIN, SOLUK = "\033[0m", "\033[1m", "\033[2m"
MAVI, YESIL, SARI, KIRMIZI, CAMGOBEGI = "\033[94m", "\033[92m", "\033[93m", "\033[91m", "\033[96m"


# ---------------------------------------------------------------- yardımcılar

def _konsolu_hazirla():
    """Windows konsolunda renkleri açar; pencere başlığını, yazı tipini ve boyutunu ayarlar."""
    if sys.platform != "win32" or not sys.stdout.isatty():
        return
    import ctypes
    from ctypes import wintypes

    k32 = ctypes.windll.kernel32
    cikis = k32.GetStdHandle(-11)
    mod = wintypes.DWORD()
    k32.GetConsoleMode(cikis, ctypes.byref(mod))
    k32.SetConsoleMode(cikis, mod.value | 0x0004)  # ANSI renk kodlarını etkinleştir
    # Hızlı düzenleme modunu kapat: açıkken pencereye tıklamak programı dondurur.
    giris = k32.GetStdHandle(-10)
    k32.GetConsoleMode(giris, ctypes.byref(mod))
    k32.SetConsoleMode(giris, (mod.value | 0x0080) & ~0x0040)
    k32.SetConsoleTitleW(PENCERE_BASLIGI)

    class YaziTipi(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.ULONG), ("nFont", wintypes.DWORD),
                    ("dwFontSize", wintypes._COORD), ("FontFamily", wintypes.UINT),
                    ("FontWeight", wintypes.UINT), ("FaceName", wintypes.WCHAR * 32)]

    yt = YaziTipi()
    yt.cbSize = ctypes.sizeof(YaziTipi)
    yt.dwFontSize.Y = 18
    yt.FontWeight = 400
    yt.FaceName = "Consolas"
    k32.SetCurrentConsoleFontEx(cikis, False, ctypes.byref(yt))
    os.system("mode con: cols=100 lines=40")
    print("\033[?25l", end="", flush=True)  # yanıp sönen imleci gizle


def bekle(saniye):
    time.sleep(saniye * HIZ)


def yaz(metin=""):
    print(metin, flush=True)


def baslik(no, metin):
    os.system("cls" if os.name == "nt" else "clear")
    yaz(f"{MAVI}{KALIN}{'═' * 98}")
    yaz(f"  {no}. {metin}")
    yaz(f"{'═' * 98}{SIFIRLA}")
    yaz()
    bekle(1.5)


def ara_baslik(metin):
    yaz()
    yaz(f"{CAMGOBEGI}{KALIN}▸ {metin}{SIFIRLA}")
    bekle(0.6)


def komut(metin, istem="PS lib>"):
    """Komutu klavyeden yazılıyormuş gibi gösterir."""
    print(f"{SOLUK}{istem}{SIFIRLA} {YESIL}", end="", flush=True)
    for harf in metin:
        print(harf, end="", flush=True)
        time.sleep(0.035 * HIZ)
    print(SIFIRLA, flush=True)
    bekle(0.5)


def tablo(basliklar, satirlar, genislikler):
    def satir_yaz(degerler, renk=""):
        hucreler = []
        for deger, g in zip(degerler, genislikler):
            deger = str(deger)
            if len(deger) > g:
                deger = deger[: g - 1] + "…"
            hucreler.append(deger.ljust(g))
        yaz(f"  {renk}{' │ '.join(hucreler)}{SIFIRLA}")

    satir_yaz(basliklar, KALIN)
    yaz("  " + "─┼─".join("─" * g for g in genislikler))
    for s in satirlar:
        satir_yaz(s)
        time.sleep(0.05 * HIZ)


def basarili(metin):
    yaz(f"  {YESIL}√ {metin}{SIFIRLA}")
    bekle(1)


def hata_dene(cagri, fonksiyon, *args, **kwargs):
    """Kural ihlali içeren bir çağrıyı dener ve servisin verdiği hata mesajını gösterir."""
    komut(cagri, istem=">>>")
    try:
        fonksiyon(*args, **kwargs)
        yaz(f"  {KIRMIZI}Beklenen hata oluşmadı!{SIFIRLA}")
    except ValueError as e:
        yaz(f"  {KIRMIZI}× Engellendi:{SIFIRLA} {e}")
    bekle(1.5)


def kitap_satiri(k):
    return (k["id"], k["baslik"], k["yazar"], k["tur"], f"{k['mevcut_adet']}/{k['toplam_adet']}")


KITAP_BASLIK = ("ID", "Başlık", "Yazar", "Tür", "Rafta")
KITAP_GENISLIK = (3, 30, 22, 17, 6)


# ---------------------------------------------------------------- bölümler

def giris():
    os.system("cls" if os.name == "nt" else "clear")
    yaz("\n" * 8)
    yaz(f"{MAVI}{KALIN}{'KÜTÜPHANE OTOMASYONU'.center(98)}{SIFIRLA}")
    yaz(f"{'Yapay Zeka ile Kodlama — Proje Ödevi'.center(98)}")
    yaz()
    yaz(f"{SOLUK}{'Python · SQLite · Tkinter · scikit-learn'.center(98)}{SIFIRLA}")
    yaz()
    yaz(f"{SARI}{'Tamamlanan aşamalar: 0. Kurulum · 1. Veritabanı · 2. Kitap ve üye servisleri'.center(98)}{SIFIRLA}")
    bekle(4)


def proje_yapisi():
    baslik(1, "Proje yapısı ve git geçmişi")
    komut("tree")
    gizli = {"venv", ".git", "__pycache__", ".pytest_cache"}

    def agac(klasor, girinti=""):
        ogeler = sorted(
            (p for p in klasor.iterdir() if p.name not in gizli and p.suffix not in {".db", ".mp4"}),
            key=lambda p: (p.is_file(), p.name.lower()),
        )
        for i, p in enumerate(ogeler):
            son = i == len(ogeler) - 1
            dal = "└── " if son else "├── "
            ad = f"{MAVI}{p.name}/{SIFIRLA}" if p.is_dir() else p.name
            yaz(f"  {girinti}{dal}{ad}")
            time.sleep(0.04 * HIZ)
            if p.is_dir():
                agac(p, girinti + ("    " if son else "│   "))

    yaz(f"  {MAVI}lib/{SIFIRLA}")
    agac(KOK)
    bekle(3)

    ara_baslik("Her aşama ayrı bir dalda geliştirilip main'e birleştirildi")
    komut("git log --oneline --graph")
    cikti = subprocess.run(
        ["git", "log", "--graph", "--format=%h %s", "main"],
        cwd=KOK, capture_output=True, text=True, encoding="utf-8",
    ).stdout
    for satir in cikti.splitlines():
        yaz(f"  {SARI}{satir}{SIFIRLA}")
        time.sleep(0.08 * HIZ)
    bekle(5)


def veritabani():
    baslik(2, "Veritabanı ve örnek veri")
    komut("python seed.py")
    cikti = subprocess.run(
        [sys.executable, "seed.py"], cwd=KOK, capture_output=True, text=True, encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
    ).stdout
    for satir in cikti.splitlines():
        yaz(f"  {satir}")
    basarili("Tablolar oluşturuldu ve örnek veriler yüklendi")

    b = baglanti_al()

    ara_baslik("Kitaplar (ilk 10 / 40)")
    kitaplar = b.execute("SELECT * FROM kitaplar ORDER BY id LIMIT 10").fetchall()
    tablo(KITAP_BASLIK, [kitap_satiri(k) for k in kitaplar], KITAP_GENISLIK)
    bekle(4)

    ara_baslik("Üyeler")
    uyeler = b.execute("SELECT * FROM uyeler ORDER BY id").fetchall()
    tablo(("ID", "Ad Soyad", "E-posta", "Kayıt tarihi"),
          [(u["id"], f"{u['ad']} {u['soyad']}", u["eposta"], u["kayit_tarihi"]) for u in uyeler],
          (3, 16, 26, 12))
    bekle(4)

    baslik(2, "Veritabanı ve örnek veri (devam)")
    ara_baslik("Şu an gecikmede olan kitaplar")
    gecikenler = b.execute(
        """SELECT u.ad || ' ' || u.soyad AS uye, k.baslik, o.son_teslim,
                  CAST(julianday('now', 'localtime') - julianday(o.son_teslim) AS INTEGER) AS gun
           FROM odunc o JOIN uyeler u ON u.id = o.uye_id JOIN kitaplar k ON k.id = o.kitap_id
           WHERE o.iade_tarihi IS NULL AND o.son_teslim < date('now', 'localtime')
           ORDER BY gun DESC"""
    ).fetchall()
    tablo(("Üye", "Kitap", "Son teslim", "Gecikme"),
          [(g["uye"], g["baslik"], g["son_teslim"], f"{g['gun']} gün") for g in gecikenler],
          (16, 30, 12, 8))
    bekle(3)

    ara_baslik("Geç iade edilip ceza alan kayıtlar (günde 5 TL)")
    cezalar = b.execute(
        """SELECT u.ad || ' ' || u.soyad AS uye, k.baslik, o.ceza
           FROM odunc o JOIN uyeler u ON u.id = o.uye_id JOIN kitaplar k ON k.id = o.kitap_id
           WHERE o.ceza > 0 ORDER BY o.ceza DESC"""
    ).fetchall()
    tablo(("Üye", "Kitap", "Ceza"),
          [(c["uye"], c["baslik"], f"{c['ceza']:.0f} TL") for c in cezalar],
          (16, 30, 8))
    bekle(3)

    ara_baslik("Veritabanı kısıtları hatalı veriyi kendisi reddediyor")
    komut("INSERT INTO kitaplar (baslik, yazar, toplam_adet, mevcut_adet) VALUES ('X', 'Y', 2, 3)",
          istem="sql>")
    try:
        b.execute("INSERT INTO kitaplar (baslik, yazar, toplam_adet, mevcut_adet) VALUES ('X','Y',2,3)")
    except Exception as e:
        yaz(f"  {KIRMIZI}× Engellendi:{SIFIRLA} {e}")
    b.rollback()
    b.close()
    bekle(4)


def servisler():
    # Gerçek veritabanı değişmesin diye RAM'de bir kopya kullanıyoruz.
    b = baglanti_al(":memory:")
    tablolari_olustur(b)
    veri_yukle(b)

    def kitap_id(baslik_):
        return b.execute("SELECT id FROM kitaplar WHERE baslik = ?", (baslik_,)).fetchone()["id"]

    baslik(3, "Kitap servisi")
    ara_baslik("Türkçe harf duyarsız arama")
    for aranan in ("ince memed", "KÜRK", "sabahattin"):
        komut(f'kitap_ara("{aranan}")', istem=">>>")
        tablo(KITAP_BASLIK, [kitap_satiri(k) for k in ks.kitap_ara(b, aranan)], KITAP_GENISLIK)
        bekle(1.5)

    ara_baslik("Kitap ekleme")
    komut('kitap_ekle("Beyaz Diş", "Jack London", tur="Macera", yil=1906, adet=2, isbn="ORNEK-0041")',
          istem=">>>")
    yeni = ks.kitap_ekle(b, "Beyaz Diş", "Jack London", tur="Macera", yil=1906, adet=2, isbn="ORNEK-0041")
    tablo(KITAP_BASLIK, [kitap_satiri(ks.kitap_getir(b, yeni))], KITAP_GENISLIK)
    basarili(f"Kitap eklendi (id = {yeni})")

    ara_baslik("Kurallar: hatalı işlemler engelleniyor")
    hata_dene('kitap_ekle("Başka Kitap", "Yazar", isbn="ORNEK-0041")',
              ks.kitap_ekle, b, "Başka Kitap", "Yazar", isbn="ORNEK-0041")
    hata_dene('kitap_ekle("", "Yazar")', ks.kitap_ekle, b, "", "Yazar")
    hata_dene('kitap_sil(<Karamazov Kardeşler>)', ks.kitap_sil, b, kitap_id("Karamazov Kardeşler"))
    hata_dene('kitap_sil(<Sapiens>)', ks.kitap_sil, b, kitap_id("Sapiens"))

    baslik(3, "Kitap servisi (devam)")
    ara_baslik("Toplam adet değişince raftaki adet de güncelleniyor")
    kozmos = kitap_id("Kozmos")
    yaz(f"  {SOLUK}Kozmos'un 1 kopyası var ve o da şu an bir üyede:{SIFIRLA}")
    tablo(KITAP_BASLIK, [kitap_satiri(ks.kitap_getir(b, kozmos))], KITAP_GENISLIK)
    bekle(1.5)
    komut("kitap_guncelle(<Kozmos>, toplam_adet=3)", istem=">>>")
    ks.kitap_guncelle(b, kozmos, toplam_adet=3)
    tablo(KITAP_BASLIK, [kitap_satiri(ks.kitap_getir(b, kozmos))], KITAP_GENISLIK)
    basarili("Toplam 3 oldu, 1 kopya üyede olduğu için rafta 2 görünüyor")
    hata_dene("kitap_guncelle(<Kozmos>, toplam_adet=0)", ks.kitap_guncelle, b, kozmos, toplam_adet=0)
    hata_dene("kitap_guncelle(<Kozmos>, mevcut_adet=99)", ks.kitap_guncelle, b, kozmos, mevcut_adet=99)

    baslik(4, "Üye servisi")
    ara_baslik("Üye ekleme ve arama")
    komut('uye_ekle("Ahmet", "Yılmaz", "0555 000 00 11", "ahmet.yilmaz@ornek.com")', istem=">>>")
    ahmet = us.uye_ekle(b, "Ahmet", "Yılmaz", "0555 000 00 11", "ahmet.yilmaz@ornek.com")
    basarili(f"Üye eklendi (id = {ahmet}), kayıt tarihi otomatik: bugün")
    for aranan in ("YILMAZ", "öztürk"):
        komut(f'uye_ara("{aranan}")', istem=">>>")
        tablo(("ID", "Ad Soyad", "Telefon", "E-posta"),
              [(u["id"], f"{u['ad']} {u['soyad']}", u["telefon"], u["eposta"])
               for u in us.uye_ara(b, aranan)],
              (3, 16, 15, 26))
        bekle(1.5)

    ara_baslik("Kurallar: hatalı işlemler engelleniyor")
    ali = b.execute("SELECT id FROM uyeler WHERE ad = 'Ali'").fetchone()["id"]
    deniz = b.execute("SELECT id FROM uyeler WHERE ad = 'Deniz'").fetchone()["id"]
    hata_dene('uye_ekle("Can", "Kara", eposta="can@ornek")',
              us.uye_ekle, b, "Can", "Kara", eposta="can@ornek")
    hata_dene('uye_ekle("Ayşe", "Kaya", eposta="ayse.yilmaz@ornek.com")',
              us.uye_ekle, b, "Ayşe", "Kaya", eposta="ayse.yilmaz@ornek.com")
    hata_dene("uye_sil(<Ali Çelik>)", us.uye_sil, b, ali)
    hata_dene("uye_sil(<Deniz Öztürk>)", us.uye_sil, b, deniz)

    ara_baslik("Ödünç geçmişi olmayan üye silinebiliyor")
    komut("uye_sil(<Ahmet Yılmaz>)", istem=">>>")
    us.uye_sil(b, ahmet)
    basarili("Üye silindi")
    b.close()
    bekle(2)


def kapanis():
    os.system("cls" if os.name == "nt" else "clear")
    yaz("\n" * 7)
    yaz(f"{YESIL}{KALIN}{'Tamamlanan: Kurulum · Veritabanı · Kitap ve üye servisleri'.center(98)}{SIFIRLA}")
    yaz()
    yaz(f"{'Sıradaki aşamalar:'.center(98)}")
    for satir in ("Ödünç verme, iade ve gecikme cezası", "Raporlar ve istatistikler",
                  "Yapay zeka: kitap öneri sistemi (TF-IDF)", "Tkinter arayüzü"):
        yaz(f"{SARI}{satir.center(98)}{SIFIRLA}")
        bekle(0.4)


def main():
    _konsolu_hazirla()

    # Kayıt yapan betik pencereyi yakalayana kadar bekleyebilmek için (isteğe bağlı).
    basla = os.environ.get("DEMO_BASLA_DOSYASI")
    if basla:
        os.system("cls")
        for _ in range(300):
            if Path(basla).exists():
                break
            time.sleep(0.1)

    giris()
    proje_yapisi()
    veritabani()
    servisler()
    kapanis()

    print("\033[?25h", end="", flush=True)  # imleci geri getir
    bitti = os.environ.get("DEMO_BITTI_DOSYASI")
    if bitti:
        Path(bitti).touch()
        time.sleep(6)
    else:
        input(f"\n{SOLUK}Çıkmak için Enter'a basın...{SIFIRLA}")


if __name__ == "__main__":
    main()
