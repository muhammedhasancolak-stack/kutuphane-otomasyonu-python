"""Üyeler sekmesi: arama, listeleme, ekleme, güncelleme, silme ve üyenin ödünç geçmişi."""

from tkinter import messagebox, ttk

from services import odunc_servis, uye_servis
from ui.ortak import Form, Tablo, arama_kutusu, guvenli, para, tarih_goster

SUTUNLAR = [
    ("ad", "Ad", 110, "w"),
    ("soyad", "Soyad", 110, "w"),
    ("telefon", "Telefon", 120, "w"),
    ("eposta", "E-posta", 200, "w"),
    ("kayit", "Kayıt tarihi", 95, "center"),
    ("elindeki", "Elindeki", 70, "center"),
]

GECMIS_SUTUNLARI = [
    ("baslik", "Kitap", 220, "w"),
    ("verilis", "Veriliş", 90, "center"),
    ("son", "Son teslim", 90, "center"),
    ("iade", "İade", 90, "center"),
    ("ceza", "Ceza", 80, "e"),
]


class UyelerSekmesi(ttk.Frame):
    def __init__(self, ust, baglanti, durum):
        super().__init__(ust, padding=10)
        self.b = baglanti
        self.durum = durum

        ust_cubuk = ttk.Frame(self)
        ust_cubuk.pack(fill="x", pady=(0, 8))
        self.arama = arama_kutusu(ust_cubuk, "Ara (ad, telefon, e-posta):", lambda _: self.yenile())
        self.sayac = ttk.Label(ust_cubuk, style="Soluk.TLabel")
        self.sayac.pack(side="right")

        govde = ttk.Frame(self)
        govde.pack(fill="both", expand=True)

        sol = ttk.Frame(govde)
        sol.pack(side="left", fill="both", expand=True)
        self.tablo = Tablo(sol, SUTUNLAR, yukseklik=12, secim_degisti=self.secildi)
        self.tablo.pack(fill="both", expand=True)

        self.gecmis_cerceve = ttk.LabelFrame(sol, text="Ödünç geçmişi", padding=6)
        self.gecmis_cerceve.pack(fill="x", pady=(8, 0))
        self.gecmis = Tablo(self.gecmis_cerceve, GECMIS_SUTUNLARI, yukseklik=6)
        self.gecmis.pack(fill="x")
        ceza_satiri = ttk.Frame(self.gecmis_cerceve)
        ceza_satiri.pack(fill="x", pady=(6, 0))
        ttk.Label(ceza_satiri, text="Sarı satır: cezası ödenmemiş kayıt", style="Soluk.TLabel").pack(side="left")
        ttk.Button(ceza_satiri, text="Seçili kaydın cezasını tahsil et",
                   command=self.ceza_tahsil).pack(side="right")

        self.form = Form(govde, "Üye bilgileri", [
            ("ad", "Ad *"), ("soyad", "Soyad *"), ("telefon", "Telefon"), ("eposta", "E-posta"),
        ])
        self.form.pack(side="left", fill="y", padx=(10, 0))
        dugmeler = ttk.Frame(self.form)
        dugmeler.grid(row=self.form.dugme_satiri, column=0, columnspan=2, pady=(10, 0), sticky="ew")
        ttk.Button(dugmeler, text="Ekle", style="Vurgu.TButton", command=self.ekle).pack(fill="x", pady=2)
        ttk.Button(dugmeler, text="Seçiliyi güncelle", command=self.guncelle).pack(fill="x", pady=2)
        ttk.Button(dugmeler, text="Seçiliyi sil", command=self.sil).pack(fill="x", pady=2)
        ttk.Button(dugmeler, text="Formu temizle", command=self.temizle).pack(fill="x", pady=2)
        ttk.Label(self.form, text="* zorunlu alan", style="Soluk.TLabel").grid(
            row=self.form.dugme_satiri + 1, column=0, columnspan=2, sticky="w", pady=(10, 0)
        )

        self.yenile()

    def yenile(self):
        secili = self.tablo.secili_id()
        metin = self.arama.get().strip()
        uyeler = uye_servis.uye_ara(self.b, metin) if metin else uye_servis.uyeleri_listele(self.b)
        # Elindeki kitap sayısı ve gecikmesi olanlar (satırı renklendirmek için)
        elindeki = {r["uye_id"]: r["sayi"] for r in self.b.execute(
            "SELECT uye_id, COUNT(*) AS sayi FROM odunc WHERE iade_tarihi IS NULL GROUP BY uye_id"
        )}
        gecikenler = {k["uye_id"] for k in odunc_servis.geciken_oduncler(self.b)}

        self.tablo.doldur(
            uyeler,
            bicimle=lambda u: {
                "kayit": tarih_goster(u["kayit_tarihi"]),
                "elindeki": elindeki.get(u["id"], 0),
            },
            etiket=lambda u: "gecikme" if u["id"] in gecikenler else None,
        )
        self.sayac.config(text=f"{len(uyeler)} üye   (kırmızı: gecikmiş kitabı var)")
        if secili and self.tablo.agac.exists(str(secili)):
            self.tablo.sec(secili)
            self.secildi(secili)
        elif secili:
            self.temizle()

    def secildi(self, uye_id):
        if uye_id is None:
            return
        uye = uye_servis.uye_getir(self.b, uye_id)
        self.form.doldur(uye)
        kayitlar = odunc_servis.uye_gecmisi(self.b, uye_id)
        toplam_ceza = sum(k["ceza"] for k in kayitlar)
        odenmemis = odunc_servis.uyenin_odenmemis_cezasi(self.b, uye_id)
        self.gecmis_cerceve.config(
            text=f"Ödünç geçmişi: {uye['ad']} {uye['soyad']}  "
                 f"({len(kayitlar)} kayıt, toplam ceza {para(toplam_ceza)}"
                 + (f", ödenmemiş {para(odenmemis)}" if odenmemis else "") + ")"
        )
        self.gecmis.doldur(
            kayitlar,
            bicimle=lambda k: {
                "verilis": tarih_goster(k["verilis_tarihi"]),
                "son": tarih_goster(k["son_teslim"]),
                "iade": tarih_goster(k["iade_tarihi"]) if k["iade_tarihi"] else "Üyede",
                "ceza": (para(k["ceza"]) + ("" if k["ceza_odendi"] else " (ödenmedi)"))
                        if k["ceza"] else "-",
            },
            etiket=lambda k: "gecikme" if k["iade_tarihi"] is None and odunc_servis.gecikme_gunu(k)
            else ("uyari" if k["ceza"] and not k["ceza_odendi"]
                  else ("soluk" if k["iade_tarihi"] else None)),
        )

    def _form_degerleri(self):
        return {a: self.form.deger(a) for a in ("ad", "soyad", "telefon", "eposta")}

    @guvenli
    def ekle(self):
        uye_id = uye_servis.uye_ekle(self.b, **self._form_degerleri())
        self.arama.set("")
        self.yenile()
        self.tablo.sec(uye_id)
        self.durum("Üye eklendi.")

    @guvenli
    def guncelle(self):
        uye_id = self._secili_veya_hata()
        uye_servis.uye_guncelle(self.b, uye_id, **self._form_degerleri())
        self.yenile()
        self.durum("Üye güncellendi.")

    @guvenli
    def sil(self):
        uye_id = self._secili_veya_hata()
        uye = uye_servis.uye_getir(self.b, uye_id)
        if not messagebox.askyesno("Silme onayı", f"{uye['ad']} {uye['soyad']} silinsin mi?"):
            return
        uye_servis.uye_sil(self.b, uye_id)
        self.temizle()
        self.yenile()
        self.durum("Üye silindi.")

    @guvenli
    def ceza_tahsil(self):
        odunc_id = self.gecmis.secili_id()
        if odunc_id is None:
            raise ValueError("Önce ödünç geçmişinden cezası ödenmemiş bir kayıt seçin.")
        if not messagebox.askyesno("Ceza tahsili", "Bu kaydın cezası tahsil edildi olarak işaretlensin mi?"):
            return
        tutar = odunc_servis.ceza_ode(self.b, odunc_id)
        self.yenile()
        self.durum(f"{para(tutar)} ceza tahsil edildi.")

    def temizle(self):
        self.form.temizle()
        self.tablo.agac.selection_remove(self.tablo.agac.selection())
        self.gecmis.doldur([])
        self.gecmis_cerceve.config(text="Ödünç geçmişi")

    def _secili_veya_hata(self):
        uye_id = self.tablo.secili_id()
        if uye_id is None:
            raise ValueError("Önce listeden bir üye seçin.")
        return uye_id
