"""Kitaplar sekmesi: arama (normal / akıllı), listeleme, ekleme, güncelleme, silme,
seçili kitaba benzer kitaplar."""

import tkinter as tk
from tkinter import messagebox, ttk

from services import kitap_servis, oneri_servis
from ui.ortak import Form, Tablo, arama_kutusu, guvenli

SUTUNLAR = [
    ("baslik", "Başlık", 230, "w"),
    ("yazar", "Yazar", 160, "w"),
    ("tur", "Tür", 120, "w"),
    ("yil", "Yıl", 55, "center"),
    ("raf", "Rafta / Toplam", 105, "center"),
]

FORM_ALANLARI = [
    ("baslik", "Başlık *"),
    ("yazar", "Yazar *"),
    ("tur", "Tür"),
    ("yil", "Yıl"),
    ("isbn", "ISBN"),
    ("toplam_adet", "Toplam adet *"),
    ("aciklama", "Açıklama"),
]


class KitaplarSekmesi(ttk.Frame):
    def __init__(self, ust, baglanti, durum):
        super().__init__(ust, padding=10)
        self.b = baglanti
        self.durum = durum  # durum çubuğuna mesaj yazan fonksiyon

        # --- Üst: arama ---
        ust_cubuk = ttk.Frame(self)
        ust_cubuk.pack(fill="x", pady=(0, 8))
        self.arama = arama_kutusu(ust_cubuk, "Ara:", lambda _: self.yenile())
        self.akilli = tk.BooleanVar(value=False)
        ttk.Checkbutton(
            ust_cubuk, text="Akıllı arama (yapay zeka: konuya göre, ör. \"uzay yolculuğu\")",
            variable=self.akilli, command=self.yenile,
        ).pack(side="left", padx=12)
        self.sayac = ttk.Label(ust_cubuk, style="Soluk.TLabel")
        self.sayac.pack(side="right")

        govde = ttk.Frame(self)
        govde.pack(fill="both", expand=True)

        # --- Sol: tablo + benzer kitaplar ---
        sol = ttk.Frame(govde)
        sol.pack(side="left", fill="both", expand=True)
        self.tablo = Tablo(sol, SUTUNLAR, yukseklik=14, secim_degisti=self.secildi)
        self.tablo.pack(fill="both", expand=True)

        benzer_cerceve = ttk.LabelFrame(sol, text="Bu kitaba benzeyenler (yapay zeka)", padding=6)
        benzer_cerceve.pack(fill="x", pady=(8, 0))
        self.benzer_tablo = Tablo(benzer_cerceve, [
            ("baslik", "Başlık", 230, "w"),
            ("yazar", "Yazar", 160, "w"),
            ("tur", "Tür", 120, "w"),
            ("puan", "Benzerlik", 80, "center"),
        ], yukseklik=4)
        self.benzer_tablo.pack(fill="x")

        # --- Sağ: form ---
        self.form = Form(govde, "Kitap bilgileri", FORM_ALANLARI)
        self.form.pack(side="left", fill="y", padx=(10, 0))
        dugmeler = ttk.Frame(self.form)
        dugmeler.grid(row=self.form.dugme_satiri, column=0, columnspan=2, pady=(10, 0), sticky="ew")
        ttk.Button(dugmeler, text="Ekle", style="Vurgu.TButton", command=self.ekle).pack(fill="x", pady=2)
        ttk.Button(dugmeler, text="Seçiliyi güncelle", command=self.guncelle).pack(fill="x", pady=2)
        ttk.Button(dugmeler, text="Seçiliyi sil", command=self.sil).pack(fill="x", pady=2)
        ttk.Button(dugmeler, text="Formu temizle", command=self.temizle).pack(fill="x", pady=2)
        ttk.Label(
            self.form, text="* zorunlu alan\nRaftaki adet, ödünç ve iadelerle\notomatik değişir.",
            style="Soluk.TLabel", justify="left",
        ).grid(row=self.form.dugme_satiri + 1, column=0, columnspan=2, sticky="w", pady=(10, 0))

        self.yenile()

    # --- Listeleme ---

    def yenile(self):
        secili = self.tablo.secili_id()
        metin = self.arama.get().strip()
        if not metin:
            kitaplar = kitap_servis.kitaplari_listele(self.b)
        elif self.akilli.get():
            sonuclar = oneri_servis.akilli_ara(self.b, metin, limit=10)
            kitaplar = [kitap_servis.kitap_getir(self.b, s["id"]) for s in sonuclar]
        else:
            kitaplar = kitap_servis.kitap_ara(self.b, metin)

        self.tablo.doldur(
            kitaplar,
            bicimle=lambda k: {"raf": f"{k['mevcut_adet']} / {k['toplam_adet']}"},
            etiket=lambda k: "uyari" if k["mevcut_adet"] == 0 else None,
        )
        self.sayac.config(text=f"{len(kitaplar)} kitap")
        if secili and self.tablo.agac.exists(str(secili)):
            self.tablo.sec(secili)
            self.secildi(secili)  # adet gibi değişen bilgiler formda da güncellensin
        elif secili:
            self.temizle()  # seçili kitap artık listede yok (arama süzdü ya da silindi)

    def secildi(self, kitap_id):
        if kitap_id is None:
            return
        self.form.doldur(kitap_servis.kitap_getir(self.b, kitap_id))
        self.benzer_tablo.doldur(
            oneri_servis.benzer_kitaplar(self.b, kitap_id, limit=4),
            bicimle=lambda o: {"puan": f"%{round(o['puan'] * 100)}"},
        )

    # --- Form işlemleri ---

    def _form_degerleri(self):
        return {
            "baslik": self.form.deger("baslik"),
            "yazar": self.form.deger("yazar"),
            "tur": self.form.deger("tur"),
            "yil": self.form.sayi("yil", "Yıl"),
            "isbn": self.form.deger("isbn"),
            "aciklama": self.form.deger("aciklama"),
        }

    @guvenli
    def ekle(self):
        adet = self.form.sayi("toplam_adet", "Toplam adet")
        kitap_id = kitap_servis.kitap_ekle(
            self.b, adet=1 if adet is None else adet, **self._form_degerleri()
        )
        self.arama.set("")
        self.yenile()
        self.tablo.sec(kitap_id)
        self.durum("Kitap eklendi.")

    @guvenli
    def guncelle(self):
        kitap_id = self._secili_veya_hata()
        alanlar = self._form_degerleri()
        adet = self.form.sayi("toplam_adet", "Toplam adet")
        if adet is not None:
            alanlar["toplam_adet"] = adet
        kitap_servis.kitap_guncelle(self.b, kitap_id, **alanlar)
        self.yenile()
        self.durum("Kitap güncellendi.")

    @guvenli
    def sil(self):
        kitap_id = self._secili_veya_hata()
        kitap = kitap_servis.kitap_getir(self.b, kitap_id)
        if not messagebox.askyesno("Silme onayı", f"'{kitap['baslik']}' silinsin mi?"):
            return
        kitap_servis.kitap_sil(self.b, kitap_id)
        self.temizle()
        self.yenile()
        self.durum("Kitap silindi.")

    def temizle(self):
        self.form.temizle()
        self.tablo.agac.selection_remove(self.tablo.agac.selection())
        self.benzer_tablo.doldur([])

    def _secili_veya_hata(self):
        kitap_id = self.tablo.secili_id()
        if kitap_id is None:
            raise ValueError("Önce listeden bir kitap seçin.")
        return kitap_id
