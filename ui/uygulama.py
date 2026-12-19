"""Ana pencere: sekmeler, tema ve durum çubuğu."""

import tkinter as tk
from tkinter import ttk

from ui.kitaplar_sekmesi import KitaplarSekmesi
from ui.odunc_sekmesi import OduncSekmesi
from ui.oneriler_sekmesi import OnerilerSekmesi
from ui.ortak import RENK_ARKA, RENK_SOLUK, RENK_VURGU
from ui.raporlar_sekmesi import RaporlarSekmesi
from ui.uyeler_sekmesi import UyelerSekmesi

SEKMELER = [
    ("Kitaplar", KitaplarSekmesi),
    ("Üyeler", UyelerSekmesi),
    ("Ödünç / İade", OduncSekmesi),
    ("Raporlar", RaporlarSekmesi),
    ("Öneriler (Yapay Zeka)", OnerilerSekmesi),
]


def tema_uygula(kok):
    stil = ttk.Style(kok)
    stil.theme_use("clam")
    yazi = ("Segoe UI", 10)
    kok.option_add("*Font", yazi)
    kok.configure(background=RENK_ARKA)

    stil.configure(".", background=RENK_ARKA, font=yazi)
    stil.configure("TNotebook", background=RENK_ARKA, borderwidth=0)
    stil.configure("TNotebook.Tab", padding=(16, 7), font=("Segoe UI", 10, "bold"))
    stil.map("TNotebook.Tab", background=[("selected", "white")],
             foreground=[("selected", RENK_VURGU)])
    stil.configure("TLabelframe", background=RENK_ARKA)
    stil.configure("TLabelframe.Label", background=RENK_ARKA, foreground=RENK_VURGU,
                   font=("Segoe UI", 10, "bold"))
    stil.configure("Treeview", rowheight=24, background="white", fieldbackground="white")
    stil.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background="#e5e9ee")
    stil.map("Treeview", background=[("selected", RENK_VURGU)],
             foreground=[("selected", "white")])
    stil.configure("Vurgu.TButton", background=RENK_VURGU, foreground="white",
                   font=("Segoe UI", 10, "bold"))
    stil.map("Vurgu.TButton", background=[("active", "#245a82")])
    stil.configure("Soluk.TLabel", foreground=RENK_SOLUK, font=("Segoe UI", 9))
    stil.configure("Durum.TLabel", background="#e5e9ee", foreground=RENK_SOLUK, padding=(10, 3))

    stil.configure("Kart.TFrame", background="white", relief="solid", borderwidth=1)
    stil.configure("KartBaslik.TLabel", background="white", foreground=RENK_SOLUK,
                   font=("Segoe UI", 9))
    stil.configure("KartDeger.TLabel", background="white", foreground=RENK_VURGU,
                   font=("Segoe UI", 15, "bold"))
    stil.configure("KartUyari.TLabel", background="white", foreground="#c0392b",
                   font=("Segoe UI", 15, "bold"))


class Uygulama(tk.Tk):
    def __init__(self, baglanti):
        super().__init__()
        self.title("Kütüphane Otomasyonu")
        self.geometry("1180x720")
        self.minsize(1000, 620)
        tema_uygula(self)

        self.durum_metni = tk.StringVar(value="Hazır.")
        ttk.Label(self, textvariable=self.durum_metni, style="Durum.TLabel").pack(
            side="bottom", fill="x"
        )

        self.defter = ttk.Notebook(self)
        self.defter.pack(fill="both", expand=True, padx=8, pady=8)
        self.sekmeler = []
        for baslik, sinif in SEKMELER:
            sekme = sinif(self.defter, baglanti, self.durum)
            self.defter.add(sekme, text=baslik)
            self.sekmeler.append(sekme)

        # Bir sekmede yapılan değişiklik (ör. ödünç verme) diğerlerinde görünsün diye,
        # sekmeye her geçişte o sekme güncel veriyle yenilenir.
        self.defter.bind("<<NotebookTabChanged>>", self._sekme_degisti)

    def _sekme_degisti(self, _olay):
        sekme = self.nametowidget(self.defter.select())
        sekme.yenile()

    def durum(self, mesaj):
        """Alttaki durum çubuğuna kısa bir bilgi yazar."""
        self.durum_metni.set(mesaj)
