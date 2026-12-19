"""Sekmelerin ortak kullandığı küçük yardımcılar: tablo, form, mesajlar, tarih biçimi.

Arayüz katmanında iş kuralı yoktur: kontrolleri servisler yapar, buradaki kod sadece
servislerin fırlattığı ValueError mesajını kullanıcıya gösterir.
"""

import functools
import tkinter as tk
from datetime import date
from tkinter import messagebox, ttk

# Renkler (tek yerden değiştirilebilir)
RENK_ARKA = "#f4f6f8"
RENK_VURGU = "#2f6f9f"
RENK_GECIKME = "#fde2e1"
RENK_UYARI = "#fff4d6"
RENK_SOLUK = "#6b7280"


def guvenli(fonksiyon):
    """Servisin fırlattığı ValueError'ı yakalayıp hata kutusunda gösterir.

    Kullanım: bir düğmenin komutunu @guvenli ile süsle.
    """
    @functools.wraps(fonksiyon)
    def sarmal(*args, **kwargs):
        try:
            return fonksiyon(*args, **kwargs)
        except ValueError as hata:
            messagebox.showerror("İşlem yapılamadı", str(hata))
    return sarmal


def tarih_goster(metin):
    """'2026-12-19' → '19.12.2026'. Boşsa '-' döner."""
    if not metin:
        return "-"
    return date.fromisoformat(metin).strftime("%d.%m.%Y")


def para(tutar):
    """15.0 → '15,00 TL'"""
    return f"{tutar:,.2f} TL".replace(",", "X").replace(".", ",").replace("X", ".")


class Tablo(ttk.Frame):
    """Kaydırma çubuklu Treeview.

    sutunlar: [(anahtar, başlık, genişlik, hizalama), ...]  hizalama: "w", "center", "e"
    doldur(satirlar): her satır bir sözlük ya da sqlite3.Row; "id" alanı satır kimliği olur.
    """

    def __init__(self, ust, sutunlar, yukseklik=12, secim_degisti=None):
        super().__init__(ust)
        self.sutunlar = sutunlar
        self.agac = ttk.Treeview(
            self, columns=[s[0] for s in sutunlar], show="headings",
            height=yukseklik, selectmode="browse",
        )
        for anahtar, baslik, genislik, hiza in sutunlar:
            self.agac.heading(anahtar, text=baslik, anchor=hiza)
            self.agac.column(anahtar, width=genislik, anchor=hiza, stretch=hiza == "w")
        self.agac.tag_configure("gecikme", background=RENK_GECIKME)
        self.agac.tag_configure("uyari", background=RENK_UYARI)
        self.agac.tag_configure("soluk", foreground=RENK_SOLUK)

        kaydirma = ttk.Scrollbar(self, orient="vertical", command=self.agac.yview)
        self.agac.configure(yscrollcommand=kaydirma.set)
        self.agac.grid(row=0, column=0, sticky="nsew")
        kaydirma.grid(row=0, column=1, sticky="ns")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)

        if secim_degisti:
            self.agac.bind("<<TreeviewSelect>>", lambda _: secim_degisti(self.secili_id()))

    def doldur(self, satirlar, bicimle=None, etiket=None):
        """Tabloyu temizleyip satırları yazar.

        bicimle(satir) → sözlük: hücrelerde ham değer yerine gösterilecek metinler.
        etiket(satir) → "gecikme" / "uyari" / "soluk" / None: satırın rengi.
        """
        self.agac.delete(*self.agac.get_children())
        for sira, satir in enumerate(satirlar):
            veri = dict(satir)
            if bicimle:
                veri.update(bicimle(satir))
            degerler = ["" if veri.get(s[0]) is None else veri.get(s[0]) for s in self.sutunlar]
            kimlik = str(veri.get("id", f"satir{sira}"))
            etiketler = (etiket(satir),) if etiket and etiket(satir) else ()
            self.agac.insert("", "end", iid=kimlik, values=degerler, tags=etiketler)

    def secili_id(self):
        """Seçili satırın id'si (int) ya da None."""
        secim = self.agac.selection()
        if not secim:
            return None
        try:
            return int(secim[0])
        except ValueError:
            return None

    def sec(self, kimlik):
        if self.agac.exists(str(kimlik)):
            self.agac.selection_set(str(kimlik))
            self.agac.see(str(kimlik))

    def satir_sayisi(self):
        return len(self.agac.get_children())


class Form(ttk.LabelFrame):
    """Etiket + giriş kutusu satırlarından oluşan basit form.

    alanlar: [(anahtar, etiket), ...]
    """

    def __init__(self, ust, baslik, alanlar):
        super().__init__(ust, text=baslik, padding=10)
        self.degiskenler = {}
        for satir, (anahtar, etiket) in enumerate(alanlar):
            ttk.Label(self, text=etiket).grid(row=satir, column=0, sticky="w", pady=3)
            degisken = tk.StringVar()
            ttk.Entry(self, textvariable=degisken, width=28).grid(
                row=satir, column=1, sticky="ew", pady=3, padx=(8, 0)
            )
            self.degiskenler[anahtar] = degisken
        self.columnconfigure(1, weight=1)
        self.dugme_satiri = len(alanlar)

    def deger(self, anahtar):
        """Kutudaki metin (baştaki/sondaki boşluklar atılmış); boşsa None."""
        metin = self.degiskenler[anahtar].get().strip()
        return metin or None

    def sayi(self, anahtar, ad):
        """Kutudaki tam sayı; boşsa None. Sayı değilse anlaşılır bir hata verir."""
        metin = self.deger(anahtar)
        if metin is None:
            return None
        try:
            return int(metin)
        except ValueError:
            raise ValueError(f"{ad} bir tam sayı olmalı.") from None

    def doldur(self, satir):
        for anahtar, degisken in self.degiskenler.items():
            deger = satir[anahtar] if satir is not None and anahtar in satir.keys() else None
            degisken.set("" if deger is None else str(deger))

    def temizle(self):
        for degisken in self.degiskenler.values():
            degisken.set("")


def arama_kutusu(ust, metin, komut):
    """Etiket + giriş kutusu; yazdıkça komut(metin) çağrılır. StringVar döndürür."""
    ttk.Label(ust, text=metin).pack(side="left")
    degisken = tk.StringVar()
    kutu = ttk.Entry(ust, textvariable=degisken, width=32)
    kutu.pack(side="left", padx=(6, 0))
    degisken.trace_add("write", lambda *_: komut(degisken.get()))
    return degisken


class SecimKutusu(ttk.Combobox):
    """Yazdıkça süzülen açılır liste. secenekler: [(id, gösterilecek metin), ...]"""

    def __init__(self, ust, width=40):
        super().__init__(ust, width=width)
        self._secenekler = []
        self.bind("<KeyRelease>", self._suz)

    def secenekleri_ayarla(self, secenekler):
        self._secenekler = list(secenekler)
        self["values"] = [m for _, m in self._secenekler]
        self.set("")

    def _suz(self, olay):
        if olay.keysym in ("Up", "Down", "Return", "Escape", "Tab"):
            return
        from database import tr_kucuk
        aranan = tr_kucuk(self.get())
        self["values"] = [m for _, m in self._secenekler if aranan in tr_kucuk(m)]

    def secili_id(self):
        """Kutudaki metne karşılık gelen id; listede yoksa None."""
        metin = self.get()
        for kimlik, gosterim in self._secenekler:
            if gosterim == metin:
                return kimlik
        return None
