"""Kütüphane Otomasyonu: masaüstü uygulamasını başlatır.

Çalıştırma:  python main.py
Veritabanı boşsa örnek veriyi (seed.py) yüklemeyi önerir.
"""

from tkinter import messagebox

from database import baglanti_al, tablolari_olustur
from seed import veri_yukle
from ui.uygulama import Uygulama


def main():
    baglanti = baglanti_al()
    tablolari_olustur(baglanti)

    uygulama = Uygulama(baglanti)
    kitap_sayisi = baglanti.execute("SELECT COUNT(*) FROM kitaplar").fetchone()[0]
    if kitap_sayisi == 0 and messagebox.askyesno(
        "Veritabanı boş",
        "Henüz hiç kitap yok. Denemek için örnek veri yüklensin mi?\n"
        "(40 kitap, 10 üye, 31 ödünç kaydı)",
    ):
        veri_yukle(baglanti)
        for sekme in uygulama.sekmeler:
            sekme.yenile()

    try:
        uygulama.mainloop()
    finally:
        baglanti.close()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # Masaüstü kısayolu pythonw ile açar (konsol yok); hata sessizce kaybolmasın.
        import traceback
        messagebox.showerror("Beklenmeyen hata", traceback.format_exc())
        raise
