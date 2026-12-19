"""Raporlar sekmesi: özet kartları ve tarih aralığıyla süzülebilen raporlar."""

import tkinter as tk
from datetime import datetime
from tkinter import ttk

from services import rapor_servis
from ui.ortak import Tablo, guvenli, para, tarih_goster

# Her rapor: (ad, sütunlar, veri getiren fonksiyon, tarih aralığı alır mı)
RAPORLAR = {
    "En çok okunan kitaplar": (
        [("sira", "#", 40, "center"), ("baslik", "Kitap", 240, "w"), ("yazar", "Yazar", 170, "w"),
         ("tur", "Tür", 130, "w"), ("okunma", "Okunma", 70, "center")],
        lambda b, bas, bit: rapor_servis.en_cok_okunan_kitaplar(b, limit=20, baslangic=bas, bitis=bit),
        True,
    ),
    "Tür dağılımı": (
        [("tur", "Tür", 160, "w"), ("okunma", "Okunma", 70, "center"),
         ("yuzde", "Yüzde", 70, "center"), ("cubuk", "", 300, "w")],
        lambda b, bas, bit: rapor_servis.tur_dagilimi(b, baslangic=bas, bitis=bit),
        True,
    ),
    "En aktif üyeler": (
        [("sira", "#", 40, "center"), ("uye", "Üye", 200, "w"), ("okunma", "Aldığı kitap", 90, "center"),
         ("elindeki", "Elindeki", 80, "center"), ("toplam_ceza", "Toplam ceza", 100, "e")],
        lambda b, bas, bit: rapor_servis.en_aktif_uyeler(b, limit=20, baslangic=bas, bitis=bit),
        True,
    ),
    "Gecikmedeki kitaplar": (
        [("baslik", "Kitap", 230, "w"), ("uye", "Üye", 150, "w"), ("telefon", "Telefon", 120, "w"),
         ("son_teslim", "Son teslim", 90, "center"), ("gecikme_gunu", "Gecikme (gün)", 100, "center"),
         ("tahmini_ceza", "Şu anki ceza", 100, "e")],
        lambda b, bas, bit: rapor_servis.gecikme_raporu(b),
        False,
    ),
    "Cezalar (iade tarihine göre)": (
        [("uye", "Üye", 200, "w"), ("gecikmeli_iade", "Geç iade sayısı", 110, "center"),
         ("toplam_ceza", "Toplam ceza", 110, "e")],
        lambda b, bas, bit: rapor_servis.ceza_raporu(b, baslangic=bas, bitis=bit),
        True,
    ),
    "Hiç okunmayan kitaplar": (
        [("baslik", "Kitap", 240, "w"), ("yazar", "Yazar", 170, "w"), ("tur", "Tür", 130, "w"),
         ("toplam_adet", "Adet", 60, "center")],
        lambda b, bas, bit: rapor_servis.hic_okunmayan_kitaplar(b),
        False,
    ),
}


def _bicimle(satir, sira):
    """Rapor satırını ekranda gösterilecek metinlere çevirir."""
    v = dict(satir)
    ek = {"sira": sira, "id": f"r{sira}"}
    if "ad" in v and "soyad" in v:
        ek["uye"] = f"{v['ad']} {v['soyad']}"
    if "yuzde" in v:
        ek["yuzde"] = f"%{v['yuzde']}"
        ek["cubuk"] = "█" * max(1, round(v["yuzde"] / 2))
    for alan in ("toplam_ceza", "tahmini_ceza"):
        if alan in v:
            ek[alan] = para(v[alan] or 0)
    if "son_teslim" in v:
        ek["son_teslim"] = tarih_goster(v["son_teslim"])
    return ek


def _tarih_oku(metin, ad):
    """'GG.AA.YYYY' metnini date'e çevirir; boşsa None."""
    metin = metin.strip()
    if not metin:
        return None
    try:
        return datetime.strptime(metin, "%d.%m.%Y").date()
    except ValueError:
        raise ValueError(f"{ad} GG.AA.YYYY biçiminde olmalı (ör. 01.12.2026).") from None


class RaporlarSekmesi(ttk.Frame):
    def __init__(self, ust, baglanti, durum):
        super().__init__(ust, padding=10)
        self.b = baglanti
        self.durum = durum

        # --- Özet kartları ---
        self.kartlar = ttk.Frame(self)
        self.kartlar.pack(fill="x")
        self.kart_degerleri = {}
        for sutun, (anahtar, baslik) in enumerate([
            ("kitap", "Kitap / kopya"), ("raf", "Rafta / üyelerde"), ("uye", "Üye"),
            ("odunc", "Aktif ödünç"), ("geciken", "Gecikmede"), ("ceza", "Ceza (alınan / bekleyen)"),
        ]):
            kart = ttk.Frame(self.kartlar, style="Kart.TFrame", padding=(14, 8))
            kart.grid(row=0, column=sutun, padx=4, sticky="nsew")
            ttk.Label(kart, text=baslik, style="KartBaslik.TLabel").pack(anchor="w")
            deger = ttk.Label(kart, style="KartDeger.TLabel")
            deger.pack(anchor="w")
            self.kart_degerleri[anahtar] = deger
            self.kartlar.columnconfigure(sutun, weight=1)

        # --- Rapor seçimi ---
        govde = ttk.Frame(self)
        govde.pack(fill="both", expand=True, pady=(12, 0))
        sol = ttk.LabelFrame(govde, text="Rapor", padding=10)
        sol.pack(side="left", fill="y")
        self.secili_rapor = tk.StringVar(value=next(iter(RAPORLAR)))
        for ad in RAPORLAR:
            ttk.Radiobutton(sol, text=ad, value=ad, variable=self.secili_rapor,
                            command=self.raporu_goster).pack(anchor="w", pady=2)

        ttk.Separator(sol).pack(fill="x", pady=10)
        ttk.Label(sol, text="Tarih aralığı (GG.AA.YYYY)").pack(anchor="w")
        self.baslangic = tk.StringVar()
        self.bitis = tk.StringVar()
        for etiket, degisken in (("Başlangıç:", self.baslangic), ("Bitiş:", self.bitis)):
            satir = ttk.Frame(sol)
            satir.pack(fill="x", pady=2)
            ttk.Label(satir, text=etiket, width=10).pack(side="left")
            ttk.Entry(satir, textvariable=degisken, width=12).pack(side="left")
        ttk.Button(sol, text="Uygula", command=self.raporu_goster).pack(fill="x", pady=(6, 2))
        ttk.Button(sol, text="Aralığı temizle", command=self.araligi_temizle).pack(fill="x")
        self.aralik_notu = ttk.Label(sol, style="Soluk.TLabel", wraplength=190, justify="left")
        self.aralik_notu.pack(anchor="w", pady=(8, 0))

        self.sag = ttk.LabelFrame(govde, padding=10)
        self.sag.pack(side="left", fill="both", expand=True, padx=(10, 0))
        self.tablo = None

        self.yenile()

    def yenile(self):
        o = rapor_servis.genel_ozet(self.b)
        self.kart_degerleri["kitap"].config(text=f"{o['kitap_cesidi']} / {o['toplam_kopya']}")
        self.kart_degerleri["raf"].config(text=f"{o['raftaki']} / {o['uyedeki']}")
        self.kart_degerleri["uye"].config(text=str(o["uye_sayisi"]))
        self.kart_degerleri["odunc"].config(text=str(o["aktif_odunc"]))
        self.kart_degerleri["geciken"].config(
            text=str(o["geciken"]), style="KartUyari.TLabel" if o["geciken"] else "KartDeger.TLabel"
        )
        self.kart_degerleri["ceza"].config(
            text=f"{para(o['kesin_ceza'])} / {para(o['bekleyen_ceza'])}"
        )
        self.raporu_goster()

    def araligi_temizle(self):
        self.baslangic.set("")
        self.bitis.set("")
        self.raporu_goster()

    @guvenli
    def raporu_goster(self):
        ad = self.secili_rapor.get()
        sutunlar, getir, aralikli = RAPORLAR[ad]
        bas = _tarih_oku(self.baslangic.get(), "Başlangıç tarihi") if aralikli else None
        bit = _tarih_oku(self.bitis.get(), "Bitiş tarihi") if aralikli else None

        if self.tablo is not None:
            self.tablo.destroy()
        self.tablo = Tablo(self.sag, sutunlar, yukseklik=16)
        self.tablo.pack(fill="both", expand=True)

        satirlar = list(getir(self.b, bas, bit))
        bicimli = [{**dict(s), **_bicimle(s, i)} for i, s in enumerate(satirlar, start=1)]
        self.tablo.doldur(
            bicimli,
            etiket=lambda s: "gecikme" if "gecikme_gunu" in s else None,
        )
        self.sag.config(text=f"{ad}  ({len(satirlar)} satır)")
        if not aralikli:
            self.aralik_notu.config(text="Bu rapor tarih aralığı kullanmaz; bugünkü durumu gösterir.")
        elif bas or bit:
            self.aralik_notu.config(
                text=f"Süzülüyor: {bas.strftime('%d.%m.%Y') if bas else 'en baştan'} – "
                     f"{bit.strftime('%d.%m.%Y') if bit else 'bugüne kadar'}"
            )
        else:
            self.aralik_notu.config(text="Tüm zamanlar gösteriliyor.")
