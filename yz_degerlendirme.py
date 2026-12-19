"""Akıllı aramanın (yapay zeka) isabetini ölçer.

Çalıştırma:  python yz_degerlendirme.py

Örnek veri (seed.py) üzerinde, her arama sorgusu için hangi kitapların gerçekten ilgili
olduğu elle belirlenmiştir (aşağıdaki SORGULAR). Akıllı aramanın döndürdüğü sıralama bu
listeyle karşılaştırılır:

- İsabet@3 (P@3): ilk 3 sonuçtan kaçı ilgili? (1,00 = üçü de ilgili)
- MRR (ortalama karşılıklı sıra): ilk ilgili kitap kaçıncı sırada? 1. sıradaysa 1,
  2. sıradaysa 0,5, 3. sıradaysa 0,33 ... Ortalaması alınır. (1,00 = hep ilk sırada)
- Alakasız@5: ilk 5 sonuç içinde ilgisiz kitap sayısının ortalaması (düşük daha iyi).

Bu tür "elle etiketlenmiş test kümesi" ile ölçüm, bilgi erişimi (information retrieval)
sistemlerini değerlendirmenin standart yoludur.

Denenen iyileştirme (20 Aralık 2026): en iyi sonucun türündeki kitaplara ek puan
("sözde ilgililik geri beslemesi") ve en iyi puanın çok altındaki sonuçları kesen göreli
eşik. Ayarlar ilk 12 sorguda seçildi; ilk 12'de isabet arttı (0,89 → 0,94) ama ayar
seçiminde kullanılmayan son 8 sorguda düştü (0,92 → 0,85). Aşırı uyum olduğu için
değişiklik ALINMADI; mevcut algoritma korundu.
"""

from database import baglanti_al, tablolari_olustur
from seed import veri_yukle
from services import oneri_servis

# sorgu → bu sorgu için ilgili sayılan kitaplar (örnek verideki başlıklar)
SORGULAR = {
    "uzay yolculuğu": {"Otostopçunun Galaksi Rehberi", "Dune", "Vakıf", "Kozmos",
                       "Zamanın Kısa Tarihi"},
    "cinayet dedektif": {"Doğu Ekspresinde Cinayet", "Ve Sonra Hiç Kalmadı",
                         "Baskerville'lerin Köpeği", "Gülün Adı"},
    "yapay zeka robot": {"Ben, Robot"},
    "aşk": {"Kürk Mantolu Madonna", "İçimizdeki Şeytan", "Huzur", "Masumiyet Müzesi",
            "Anna Karenina", "Çalıkuşu", "Aylak Adam", "Kuyucaklı Yusuf"},
    "totaliter devlet baskı": {"1984", "Hayvan Çiftliği", "Cesur Yeni Dünya", "Fahrenheit 451"},
    "büyü ejderha macera": {"Hobbit", "Yüzük Kardeşliği", "Rüzgârın Adı"},
    "evren ve yıldızlar": {"Kozmos", "Zamanın Kısa Tarihi"},
    "evrim ve genler": {"Bencil Gen", "Sapiens"},
    "yalnızlık ve yabancılaşma": {"Tutunamayanlar", "Aylak Adam", "Dönüşüm", "Yabancı",
                                  "Tehlikeli Oyunlar"},
    "vicdan azabı": {"Suç ve Ceza"},
    "köyde ağaya isyan": {"İnce Memed"},
    "gelecekte sansür": {"Fahrenheit 451", "1984", "Cesur Yeni Dünya"},
    "trende cinayet": {"Doğu Ekspresinde Cinayet"},
    "gezegen imparatorluk": {"Dune", "Vakıf"},
    "yoksulluk ve adalet": {"Sefiller", "Fareler ve İnsanlar", "Kuyucaklı Yusuf"},
    "hayal ve kader": {"Simyacı", "Küçük Prens"},
    "istanbulda aşk": {"Huzur", "Masumiyet Müzesi", "İçimizdeki Şeytan"},
    "hayvanların devrimi": {"Hayvan Çiftliği"},
    "matematikle geleceği görmek": {"Vakıf"},
    "manastırda gizem": {"Gülün Adı"},
}


def degerlendir(arama_fonksiyonu, baglanti, ayrintili=False):
    """Her sorgu için metrikleri hesaplar; ortalamaları sözlük olarak döndürür."""
    toplam = {"p3": 0.0, "mrr": 0.0, "alakasiz5": 0.0}
    for sorgu, ilgili in SORGULAR.items():
        sonuc = [s["baslik"] for s in arama_fonksiyonu(baglanti, sorgu, limit=5)]
        p3 = sum(b in ilgili for b in sonuc[:3]) / min(3, len(ilgili))
        mrr = next((1 / (i + 1) for i, b in enumerate(sonuc) if b in ilgili), 0.0)
        alakasiz = sum(b not in ilgili for b in sonuc[:5])
        toplam["p3"] += p3
        toplam["mrr"] += mrr
        toplam["alakasiz5"] += alakasiz
        if ayrintili:
            isaretli = [("✓ " if b in ilgili else "✗ ") + b for b in sonuc]
            print(f"  {sorgu:<28} P@3={p3:.2f}  MRR={mrr:.2f}  → {', '.join(isaretli)}")
    n = len(SORGULAR)
    return {k: v / n for k, v in toplam.items()}


def ornek_veritabani():
    b = baglanti_al(":memory:")
    tablolari_olustur(b)
    veri_yukle(b)
    return b


if __name__ == "__main__":
    b = ornek_veritabani()
    print(f"Akıllı arama değerlendirmesi ({len(SORGULAR)} sorgu, örnek veri)\n")
    sonuc = degerlendir(oneri_servis.akilli_ara, b, ayrintili=True)
    print(f"\nİsabet@3 (P@3): {sonuc['p3']:.2f}   MRR: {sonuc['mrr']:.2f}   "
          f"Alakasız@5: {sonuc['alakasiz5']:.2f}")
