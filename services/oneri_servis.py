"""Yapay zeka destekli öneri ve akıllı arama (TF-IDF + kosinüs benzerliği).

Nasıl çalışır?
1. Her kitap için bir metin oluşturulur: başlık + yazar + tür + açıklama.
2. TF-IDF bu metinleri sayı vektörlerine çevirir. Bir kitapta sık geçen ama diğer
   kitaplarda az geçen ifadeler (ör. "ejderha", "dedektif") yüksek ağırlık alır.
3. Metin kelime yerine 3-5 harflik parçalara bölünür (char n-gram). Böylece Türkçe ekler
   sorun olmaz: "dedektif", "dedektiflik" ve "dedektifin" ortak parçalar paylaşır.
4. İki vektör arasındaki kosinüs benzerliği 0 ile 1 arasında bir puandır; 1'e yakın
   olması kitapların konu olarak birbirine benzediğini gösterir.

Öneri: üyenin okuduğu kitapların vektörlerinin ortalaması "okuma zevki" kabul edilir ve
bu profile en çok benzeyen, henüz okumadığı kitaplar önerilir. Hiç kaydı olmayan yeni
üyeye en çok okunan kitaplar önerilir (soğuk başlangıç sorunu).

Bu modül sadece okuma yapar; veritabanında hiçbir şeyi değiştirmez.
"""

import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from database import tr_kucuk
from services.rapor_servis import en_cok_okunan_kitaplar

# Anlam taşımayan sık kelimeler: vektörde gürültü yapmasınlar diye çıkarılır.
DURAK_KELIMELER = {
    "ve", "ile", "bir", "bu", "şu", "o", "da", "de", "için", "gibi", "kadar", "üzerine",
    "üzerinden", "olan", "olarak", "ama", "fakat", "veya", "ya", "ki", "mi", "çok", "daha",
    "en", "her", "kendi", "arasında", "sonra", "önce", "kim", "ne", "bakış",
}

# Benzerlik bu değerin altındaysa sonuç "alakasız" sayılıp gösterilmez.
ESIK = 0.05
# Kişisel öneride daha seçici olunur; boş kalan yerler popüler kitaplarla doldurulur.
ONERI_ESIGI = 0.08


def _kitap_metni(kitap):
    """Kitabı vektöre çevrilecek tek bir metne dönüştürür.

    Tür iki kez eklenir: aynı türden kitapların birbirine yakın çıkması için ağırlığı artar.
    """
    parcalar = [kitap["baslik"], kitap["yazar"], kitap["tur"], kitap["tur"], kitap["aciklama"]]
    metin = tr_kucuk(" ".join(p for p in parcalar if p))
    kelimeler = re.findall(r"\w+", metin)
    return " ".join(k for k in kelimeler if k not in DURAK_KELIMELER)


class _Model:
    """Tüm kitapların TF-IDF vektörleri. Her çağrıda güncel veriden yeniden kurulur
    (birkaç yüz kitap için milisaniyeler sürer; ayrıca kaydetmeye gerek yok)."""

    def __init__(self, baglanti):
        self.kitaplar = baglanti.execute("SELECT * FROM kitaplar ORDER BY id").fetchall()
        self.sira = {k["id"]: i for i, k in enumerate(self.kitaplar)}
        self.vektorlestirici = TfidfVectorizer(
            analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True
        )
        if self.kitaplar:
            self.X = self.vektorlestirici.fit_transform(
                [_kitap_metni(k) for k in self.kitaplar]
            )

    def benzerlik(self, vektor):
        """Verilen vektörün her kitapla kosinüs benzerliği (kitap sırasıyla)."""
        return cosine_similarity(vektor, self.X).ravel()

    def kitap_vektoru(self, kitap_idleri):
        """Kitapların vektörlerinin ortalaması (tek kitap için kendi vektörü)."""
        satirlar = [self.sira[i] for i in kitap_idleri if i in self.sira]
        return np.asarray(self.X[satirlar].mean(axis=0))


def _sonuc(kitap, puan, neden):
    return {
        "id": kitap["id"],
        "baslik": kitap["baslik"],
        "yazar": kitap["yazar"],
        "tur": kitap["tur"],
        "rafta": kitap["mevcut_adet"] > 0,
        "puan": round(float(puan), 3),
        "neden": neden,
    }


def benzer_kitaplar(baglanti, kitap_id, limit=5):
    """Bir kitaba konu olarak en çok benzeyen kitaplar ("Bunu okuyan şunu da sever")."""
    model = _Model(baglanti)
    if kitap_id not in model.sira:
        raise ValueError("Kitap bulunamadı.")
    hedef = model.kitaplar[model.sira[kitap_id]]
    puanlar = model.benzerlik(model.kitap_vektoru([kitap_id]))

    sonuc = []
    for i in puanlar.argsort()[::-1]:
        kitap = model.kitaplar[i]
        if kitap["id"] == kitap_id or puanlar[i] < ESIK:
            continue
        sonuc.append(_sonuc(kitap, puanlar[i], f"'{hedef['baslik']}' kitabına benziyor"))
        if len(sonuc) == limit:
            break
    return sonuc


def kitap_oner(baglanti, uye_id, limit=5, sadece_raftakiler=False):
    """Üyenin okuma geçmişine göre kişisel kitap önerileri.

    Her öneri: {"id", "baslik", "yazar", "tur", "rafta", "puan", "neden"}
    "neden", önerinin üyenin okuduğu hangi kitaba benzediği için yapıldığını açıklar.
    Hiç kaydı olmayan üyeye en çok okunan kitaplar önerilir (puan 0, neden "Popüler...").
    Yeterince benzer kitap yoksa kalan yerler de popüler kitaplarla doldurulur.
    """
    if baglanti.execute("SELECT 1 FROM uyeler WHERE id = ?", (uye_id,)).fetchone() is None:
        raise ValueError("Üye bulunamadı.")

    okunanlar = [
        r["kitap_id"]
        for r in baglanti.execute("SELECT DISTINCT kitap_id FROM odunc WHERE uye_id = ?", (uye_id,))
    ]
    model = _Model(baglanti)

    def uygun(kitap):
        return kitap["id"] not in okunanlar and (not sadece_raftakiler or kitap["mevcut_adet"] > 0)

    if not okunanlar:
        return _populer_oneriler(baglanti, model, uygun, limit)

    puanlar = model.benzerlik(model.kitap_vektoru(okunanlar))
    # "Neden" açıklaması için: her kitabın, okunan kitaplar içinde en çok benzediği hangisi?
    okunan_sira = [model.sira[i] for i in okunanlar]
    tekil = cosine_similarity(model.X, model.X[okunan_sira])

    sonuc = []
    for i in puanlar.argsort()[::-1]:
        kitap = model.kitaplar[i]
        if not uygun(kitap) or puanlar[i] < ONERI_ESIGI:
            continue
        en_yakin = model.kitaplar[okunan_sira[int(tekil[i].argmax())]]
        sonuc.append(_sonuc(kitap, puanlar[i], f"'{en_yakin['baslik']}' okuduğunuz için"))
        if len(sonuc) == limit:
            break

    if len(sonuc) < limit:
        onerilenler = {o["id"] for o in sonuc}
        sonuc += _populer_oneriler(
            baglanti, model, lambda k: uygun(k) and k["id"] not in onerilenler, limit - len(sonuc)
        )
    return sonuc


def _populer_oneriler(baglanti, model, uygun, limit):
    """Soğuk başlangıç: geçmişi olmayan üyeye en çok okunan uygun kitaplar."""
    sonuc = []
    for satir in en_cok_okunan_kitaplar(baglanti, limit=len(model.kitaplar)):
        kitap = model.kitaplar[model.sira[satir["id"]]]
        if uygun(kitap):
            sonuc.append(_sonuc(kitap, 0, f"Popüler: {satir['okunma']} kez okundu"))
        if len(sonuc) == limit:
            break
    return sonuc


def akilli_ara(baglanti, sorgu, limit=5):
    """Anlama yakın arama: "uzay yolculuğu", "cinayet dedektif" gibi konu ifadeleriyle
    kitap bulur. Kelime birebir geçmese de (ek almış olsa da) benzer kitapları getirir.

    Her sonuç: {"id", "baslik", "yazar", "tur", "rafta", "puan", "neden"}
    """
    if not sorgu or not sorgu.strip():
        raise ValueError("Arama metni boş olamaz.")
    model = _Model(baglanti)
    if not model.kitaplar:
        return []

    sorgu_metni = " ".join(
        k for k in re.findall(r"\w+", tr_kucuk(sorgu)) if k not in DURAK_KELIMELER
    ) or tr_kucuk(sorgu)
    puanlar = model.benzerlik(model.vektorlestirici.transform([sorgu_metni]))

    sonuc = []
    for i in puanlar.argsort()[::-1]:
        if puanlar[i] < ESIK:
            break
        sonuc.append(_sonuc(model.kitaplar[i], puanlar[i], f"'{sorgu.strip()}' ile ilgili"))
        if len(sonuc) == limit:
            break
    return sonuc


if __name__ == "__main__":
    # Konsolda hızlı bakış:  python -m services.oneri_servis
    # Önce `python seed.py` ile örnek veri yüklenmiş olmalı.
    from database import baglanti_al, tablolari_olustur

    with baglanti_al() as b:
        tablolari_olustur(b)
        for uye in b.execute("SELECT * FROM uyeler ORDER BY id"):
            print(f"\n=== {uye['ad']} {uye['soyad']} için öneriler ===")
            for o in kitap_oner(b, uye["id"], limit=3):
                rafta = "" if o["rafta"] else "  (şu an rafta yok)"
                print(f"- {o['baslik']} ({o['tur']})  puan {o['puan']}  ← {o['neden']}{rafta}")

        for sorgu in ("uzay yolculuğu", "cinayet dedektif", "yapay zeka robot", "aşk"):
            print(f"\n=== Akıllı arama: '{sorgu}' ===")
            for s in akilli_ara(b, sorgu, limit=3):
                print(f"- {s['baslik']}  puan {s['puan']}")
