"""Öneriler sekmesi: üyenin okuma geçmişine göre yapay zeka destekli kitap önerileri."""

import tkinter as tk
from tkinter import messagebox, ttk

from services import odunc_servis, oneri_servis, uye_servis
from ui.ortak import SecimKutusu, Tablo, guvenli, tarih_goster

ACIKLAMA = (
    "Nasıl çalışır? Her kitabın başlık, yazar, tür ve açıklaması TF-IDF yöntemiyle sayı "
    "vektörlerine çevrilir. Üyenin okuduğu kitapların ortalaması onun okuma zevki kabul edilir "
    "ve bu zevke kosinüs benzerliği en yüksek olan, henüz okumadığı kitaplar önerilir. "
    "Hiç kitap almamış üyeye en çok okunan kitaplar önerilir."
)


class OnerilerSekmesi(ttk.Frame):
    def __init__(self, ust, baglanti, durum):
        super().__init__(ust, padding=10)
        self.b = baglanti
        self.durum = durum

        cubuk = ttk.Frame(self)
        cubuk.pack(fill="x")
        ttk.Label(cubuk, text="Üye:").pack(side="left")
        self.uye_kutusu = SecimKutusu(cubuk, width=34)
        self.uye_kutusu.pack(side="left", padx=(6, 12))
        self.uye_kutusu.bind("<<ComboboxSelected>>", lambda _: self.onerileri_goster())
        self.raftakiler = tk.BooleanVar(value=True)
        ttk.Checkbutton(cubuk, text="Sadece raftaki kitaplar", variable=self.raftakiler,
                        command=self.onerileri_goster).pack(side="left")
        ttk.Button(cubuk, text="Seçili kitabı bu üyeye ödünç ver", style="Vurgu.TButton",
                   command=self.odunc_ver).pack(side="right")

        ttk.Label(self, text=ACIKLAMA, style="Soluk.TLabel", wraplength=1050,
                  justify="left").pack(fill="x", pady=(8, 8))

        govde = ttk.Frame(self)
        govde.pack(fill="both", expand=True)

        # Sağ panel önce yerleştirilir ki sol taraf kalan genişliği doldursun, sağ sıkışmasın.
        gecmis = ttk.LabelFrame(govde, text="Üyenin okudukları", padding=8)
        gecmis.pack(side="right", fill="y", padx=(10, 0))
        self.gecmis = Tablo(gecmis, [
            ("baslik", "Kitap", 175, "w"),
            ("tur", "Tür", 105, "w"),
        ], yukseklik=14)
        self.gecmis.pack(fill="both", expand=True)

        self.oneri_cerceve = ttk.LabelFrame(govde, text="Öneriler", padding=8)
        self.oneri_cerceve.pack(side="left", fill="both", expand=True)
        self.tablo = Tablo(self.oneri_cerceve, [
            ("sira", "#", 30, "center"),
            ("baslik", "Kitap", 170, "w"),
            ("yazar", "Yazar", 140, "w"),
            ("tur", "Tür", 105, "w"),
            ("uyum", "Uyum", 50, "center"),
            ("neden", "Neden önerildi?", 250, "w"),
        ], yukseklik=14)
        self.tablo.pack(fill="both", expand=True)

        self.yenile()

    def yenile(self):
        secili = self.uye_kutusu.secili_id()
        secenekler = [
            (u["id"], f"{u['ad']} {u['soyad']}  (#{u['id']})")
            for u in uye_servis.uyeleri_listele(self.b)
        ]
        self.uye_kutusu.secenekleri_ayarla(secenekler)
        if secili:
            self.uye_kutusu.set(dict(secenekler).get(secili, ""))
        elif secenekler:
            self.uye_kutusu.set(secenekler[0][1])
        self.onerileri_goster()

    def onerileri_goster(self):
        uye_id = self.uye_kutusu.secili_id()
        if uye_id is None:
            self.tablo.doldur([])
            self.gecmis.doldur([])
            return
        oneriler = oneri_servis.kitap_oner(
            self.b, uye_id, limit=10, sadece_raftakiler=self.raftakiler.get()
        )
        self.tablo.doldur(
            [{**o, "sira": i} for i, o in enumerate(oneriler, start=1)],
            bicimle=lambda o: {"uyum": f"%{round(o['puan'] * 100)}" if o["puan"] else "-"},
            etiket=lambda o: None if o["rafta"] else "soluk",
        )
        okunanlar = odunc_servis.uye_gecmisi(self.b, uye_id)
        self.gecmis.doldur(
            okunanlar,
            bicimle=lambda k: {"tur": self._tur(k["kitap_id"])},
        )
        uye = uye_servis.uye_getir(self.b, uye_id)
        self.oneri_cerceve.config(text=f"{uye['ad']} {uye['soyad']} için öneriler")

    def _tur(self, kitap_id):
        satir = self.b.execute("SELECT tur FROM kitaplar WHERE id = ?", (kitap_id,)).fetchone()
        return satir["tur"] if satir else ""

    @guvenli
    def odunc_ver(self):
        uye_id = self.uye_kutusu.secili_id()
        kitap_id = self.tablo.secili_id()
        if uye_id is None or kitap_id is None:
            raise ValueError("Bir üye ve önerilerden bir kitap seçin.")
        odunc_id = odunc_servis.odunc_ver(self.b, kitap_id, uye_id)
        kayit = odunc_servis.odunc_getir(self.b, odunc_id)
        messagebox.showinfo(
            "Ödünç verildi",
            f"'{kayit['baslik']}' → {kayit['ad']} {kayit['soyad']}\n"
            f"Son teslim tarihi: {tarih_goster(kayit['son_teslim'])}",
        )
        self.onerileri_goster()
        self.durum("Önerilen kitap ödünç verildi.")
