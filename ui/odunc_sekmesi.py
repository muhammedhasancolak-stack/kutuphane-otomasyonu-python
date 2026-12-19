"""Ödünç / İade sekmesi: ödünç verme, aktif ödünçler, gecikenler ve iade alma."""

import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

from services import kitap_servis, odunc_servis, uye_servis
from ui.ortak import SecimKutusu, Tablo, guvenli, para, tarih_goster

SUTUNLAR = [
    ("baslik", "Kitap", 220, "w"),
    ("uye", "Üye", 150, "w"),
    ("verilis", "Veriliş", 90, "center"),
    ("son", "Son teslim", 90, "center"),
    ("durum", "Durum", 120, "center"),
    ("ceza", "Şimdi iade ederse", 120, "e"),
]


class OduncSekmesi(ttk.Frame):
    def __init__(self, ust, baglanti, durum):
        super().__init__(ust, padding=10)
        self.b = baglanti
        self.durum = durum

        # --- Ödünç verme ---
        ver = ttk.LabelFrame(self, text="Ödünç ver", padding=10)
        ver.pack(fill="x")
        ttk.Label(ver, text="Üye:").grid(row=0, column=0, sticky="w")
        self.uye_kutusu = SecimKutusu(ver, width=34)
        self.uye_kutusu.grid(row=0, column=1, padx=(6, 18), sticky="w")
        self.uye_kutusu.bind("<<ComboboxSelected>>", lambda _: self.uye_bilgisi())
        ttk.Label(ver, text="Kitap (sadece raftakiler):").grid(row=0, column=2, sticky="w")
        self.kitap_kutusu = SecimKutusu(ver, width=42)
        self.kitap_kutusu.grid(row=0, column=3, padx=(6, 18), sticky="w")
        ttk.Button(ver, text="Ödünç ver", style="Vurgu.TButton", command=self.odunc_ver).grid(
            row=0, column=4
        )
        self.uye_durumu = ttk.Label(ver, style="Soluk.TLabel")
        self.uye_durumu.grid(row=1, column=1, columnspan=4, sticky="w", pady=(6, 0))
        ttk.Label(
            ver, style="Soluk.TLabel",
            text=f"Kurallar: {odunc_servis.ODUNC_SURESI_GUN} gün süre, gecikilen gün başına "
                 f"{para(odunc_servis.GUNLUK_CEZA)} ceza, en fazla {odunc_servis.MAKS_KITAP} kitap, "
                 "gecikmiş kitabı olan üye yeni kitap alamaz.",
        ).grid(row=2, column=0, columnspan=5, sticky="w", pady=(4, 0))

        # --- Aktif ödünçler ---
        liste = ttk.LabelFrame(self, text="Üyelerdeki kitaplar", padding=10)
        liste.pack(fill="both", expand=True, pady=(10, 0))
        cubuk = ttk.Frame(liste)
        cubuk.pack(fill="x", pady=(0, 6))
        self.filtre = tk.StringVar(value="hepsi")
        ttk.Radiobutton(cubuk, text="Hepsi", value="hepsi", variable=self.filtre,
                        command=self.yenile).pack(side="left")
        ttk.Radiobutton(cubuk, text="Sadece gecikenler", value="geciken", variable=self.filtre,
                        command=self.yenile).pack(side="left", padx=10)
        self.sayac = ttk.Label(cubuk, style="Soluk.TLabel")
        self.sayac.pack(side="left", padx=10)
        ttk.Button(cubuk, text="Seçili kitabı iade al", style="Vurgu.TButton",
                   command=self.iade_al).pack(side="right")

        self.tablo = Tablo(liste, SUTUNLAR, yukseklik=14)
        self.tablo.pack(fill="both", expand=True)
        self.tablo.agac.bind("<Double-1>", lambda _: self.iade_al())

        self.yenile()

    def yenile(self):
        self.uye_kutusu.secenekleri_ayarla(
            (u["id"], f"{u['ad']} {u['soyad']}  (#{u['id']})")
            for u in uye_servis.uyeleri_listele(self.b)
        )
        self.kitap_kutusu.secenekleri_ayarla(
            (k["id"], f"{k['baslik']} - {k['yazar']}  ({k['mevcut_adet']} rafta)")
            for k in kitap_servis.kitaplari_listele(self.b) if k["mevcut_adet"] > 0
        )
        self.uye_durumu.config(text="")

        bugun = date.today()
        if self.filtre.get() == "geciken":
            kayitlar = odunc_servis.geciken_oduncler(self.b, bugun)
        else:
            kayitlar = odunc_servis.aktif_oduncler(self.b)

        def bicimle(k):
            gecikme = odunc_servis.gecikme_gunu(k, bugun)
            kalan = (date.fromisoformat(k["son_teslim"]) - bugun).days
            return {
                "uye": f"{k['ad']} {k['soyad']}",
                "verilis": tarih_goster(k["verilis_tarihi"]),
                "son": tarih_goster(k["son_teslim"]),
                "durum": f"{gecikme} gün gecikti" if gecikme
                         else ("Bugün son gün" if kalan == 0 else f"{kalan} gün kaldı"),
                "ceza": para(odunc_servis.ceza_hesapla(k["son_teslim"], bugun)) if gecikme else "-",
            }

        def etiket(k):
            if odunc_servis.gecikme_gunu(k, bugun):
                return "gecikme"
            return "uyari" if (date.fromisoformat(k["son_teslim"]) - bugun).days <= 2 else None

        self.tablo.doldur(kayitlar, bicimle=bicimle, etiket=etiket)
        geciken = len(odunc_servis.geciken_oduncler(self.b, bugun))
        self.sayac.config(text=f"{len(kayitlar)} kayıt  |  {geciken} gecikmiş (kırmızı)  |  "
                               "sarı: son 2 gün  |  çift tıklayınca iade")

    def uye_bilgisi(self):
        uye_id = self.uye_kutusu.secili_id()
        if uye_id is None:
            return
        elindeki = odunc_servis.uyenin_elindeki_kitaplar(self.b, uye_id)
        geciken = odunc_servis.uyenin_geciken_kitaplari(self.b, uye_id)
        metin = f"Elindeki kitap: {len(elindeki)} / {odunc_servis.MAKS_KITAP}"
        if elindeki:
            metin += "  (" + ", ".join(k["baslik"] for k in elindeki) + ")"
        if geciken:
            metin += f"   ⚠ {len(geciken)} kitabı gecikmede, yeni kitap alamaz."
        self.uye_durumu.config(text=metin)

    @guvenli
    def odunc_ver(self):
        uye_id = self.uye_kutusu.secili_id()
        kitap_id = self.kitap_kutusu.secili_id()
        if uye_id is None or kitap_id is None:
            raise ValueError("Listeden bir üye ve bir kitap seçin.")
        odunc_id = odunc_servis.odunc_ver(self.b, kitap_id, uye_id)
        kayit = odunc_servis.odunc_getir(self.b, odunc_id)
        self.yenile()
        self.tablo.sec(odunc_id)
        messagebox.showinfo(
            "Ödünç verildi",
            f"'{kayit['baslik']}' → {kayit['ad']} {kayit['soyad']}\n"
            f"Son teslim tarihi: {tarih_goster(kayit['son_teslim'])}",
        )
        self.durum("Kitap ödünç verildi.")

    @guvenli
    def iade_al(self):
        odunc_id = self.tablo.secili_id()
        if odunc_id is None:
            raise ValueError("Önce listeden iade edilecek kaydı seçin.")
        kayit = odunc_servis.odunc_getir(self.b, odunc_id)
        if not messagebox.askyesno(
            "İade onayı", f"'{kayit['baslik']}' ({kayit['ad']} {kayit['soyad']}) iade alınsın mı?"
        ):
            return
        ceza = odunc_servis.iade_al(self.b, odunc_id)
        self.yenile()
        if ceza:
            messagebox.showwarning(
                "Gecikmeli iade",
                f"Kitap {int(ceza // odunc_servis.GUNLUK_CEZA)} gün geç getirildi.\n"
                f"Ceza: {para(ceza)}",
            )
        else:
            messagebox.showinfo("İade alındı", "Kitap zamanında iade edildi, ceza yok.")
        self.durum("Kitap iade alındı.")
