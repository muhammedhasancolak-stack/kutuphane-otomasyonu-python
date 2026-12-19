"""Raporlar ve istatistikler: en çok okunanlar, tür dağılımı, aktif üyeler, gecikmeler, cezalar.

Bu modül sadece okuma yapar; veritabanında hiçbir şeyi değiştirmez.
"Okunma" = ödünç alınma sayısıdır (iade edilmiş ve hâlâ üyede olan kayıtlar birlikte).
Tarih aralığı alan raporlarda `baslangic` ve `bitis` dahildir ('YYYY-MM-DD' ya da date).
"""

from services.odunc_servis import GUNLUK_CEZA, _tarih


def _aralik_kosulu(baslangic, bitis, sutun="o.verilis_tarihi"):
    """İsteğe bağlı tarih aralığı için SQL koşulu ve parametreleri üretir."""
    kosullar, parametreler = [], []
    if baslangic is not None:
        kosullar.append(f"{sutun} >= ?")
        parametreler.append(_tarih(baslangic).isoformat())
    if bitis is not None:
        kosullar.append(f"{sutun} <= ?")
        parametreler.append(_tarih(bitis).isoformat())
    return (" AND ".join(kosullar) or "1 = 1"), parametreler


def en_cok_okunan_kitaplar(baglanti, limit=10, baslangic=None, bitis=None):
    """Ödünç sayısına göre en popüler kitaplar. Eşitlikte başlığa göre sıralanır.

    Her satır: id, baslik, yazar, tur, okunma
    """
    kosul, parametreler = _aralik_kosulu(baslangic, bitis)
    return baglanti.execute(
        f"""SELECT k.id, k.baslik, k.yazar, k.tur, COUNT(*) AS okunma
            FROM odunc o JOIN kitaplar k ON k.id = o.kitap_id
            WHERE {kosul}
            GROUP BY k.id
            ORDER BY okunma DESC, k.baslik COLLATE TURKCE
            LIMIT ?""",
        (*parametreler, limit),
    ).fetchall()


def tur_dagilimi(baglanti, baslangic=None, bitis=None):
    """Tür başına ödünç sayısı ve toplam içindeki yüzdesi (en çok okunan tür önce).

    Her eleman: {"tur", "okunma", "yuzde"}
    """
    kosul, parametreler = _aralik_kosulu(baslangic, bitis)
    satirlar = baglanti.execute(
        f"""SELECT COALESCE(k.tur, 'Belirtilmemiş') AS tur, COUNT(*) AS okunma
            FROM odunc o JOIN kitaplar k ON k.id = o.kitap_id
            WHERE {kosul}
            GROUP BY 1
            ORDER BY okunma DESC, tur COLLATE TURKCE""",
        parametreler,
    ).fetchall()
    toplam = sum(s["okunma"] for s in satirlar)
    return [
        {"tur": s["tur"], "okunma": s["okunma"], "yuzde": round(100 * s["okunma"] / toplam, 1)}
        for s in satirlar
    ]


def en_aktif_uyeler(baglanti, limit=10, baslangic=None, bitis=None):
    """En çok kitap ödünç alan üyeler.

    Her satır: id, ad, soyad, okunma, elindeki (iade etmediği kitap sayısı), toplam_ceza
    """
    kosul, parametreler = _aralik_kosulu(baslangic, bitis)
    return baglanti.execute(
        f"""SELECT u.id, u.ad, u.soyad,
                   COUNT(*) AS okunma,
                   SUM(o.iade_tarihi IS NULL) AS elindeki,
                   SUM(o.ceza) AS toplam_ceza
            FROM odunc o JOIN uyeler u ON u.id = o.uye_id
            WHERE {kosul}
            GROUP BY u.id
            ORDER BY okunma DESC, u.ad COLLATE TURKCE, u.soyad COLLATE TURKCE
            LIMIT ?""",
        (*parametreler, limit),
    ).fetchall()


def hic_okunmayan_kitaplar(baglanti):
    """Hiç ödünç alınmamış kitaplar (kütüphanenin az ilgi gören kitapları)."""
    return baglanti.execute(
        """SELECT k.* FROM kitaplar k
           WHERE NOT EXISTS (SELECT 1 FROM odunc o WHERE o.kitap_id = k.id)
           ORDER BY k.baslik COLLATE TURKCE"""
    ).fetchall()


def gecikme_raporu(baglanti, bugun=None):
    """Gecikmedeki kitaplar: kim, hangi kitap, kaç gün, bugün iade etse ödeyeceği ceza.

    Her eleman: {"odunc_id", "kitap_id", "uye_id", "baslik", "uye", "telefon", "son_teslim",
    "gecikme_gunu", "tahmini_ceza"}. En çok geciken önce.
    """
    bugun = _tarih(bugun)
    satirlar = baglanti.execute(
        """SELECT o.id, o.son_teslim, o.kitap_id, o.uye_id, k.baslik, u.ad, u.soyad, u.telefon
           FROM odunc o
           JOIN kitaplar k ON k.id = o.kitap_id
           JOIN uyeler u ON u.id = o.uye_id
           WHERE o.iade_tarihi IS NULL AND o.son_teslim < ?
           ORDER BY o.son_teslim, o.id""",
        (bugun.isoformat(),),
    ).fetchall()
    rapor = []
    for s in satirlar:
        gun = (bugun - _tarih(s["son_teslim"])).days
        rapor.append({
            "odunc_id": s["id"],
            "kitap_id": s["kitap_id"],
            "uye_id": s["uye_id"],
            "baslik": s["baslik"],
            "uye": f"{s['ad']} {s['soyad']}",
            "telefon": s["telefon"],
            "son_teslim": s["son_teslim"],
            "gecikme_gunu": gun,
            "tahmini_ceza": gun * GUNLUK_CEZA,
        })
    return rapor


def ceza_raporu(baglanti, baslangic=None, bitis=None):
    """Kesinleşmiş (iade anında yazılmış) cezaları üye bazında toplar.

    Tarih aralığı iade tarihine göre uygulanır.
    Her satır: id, ad, soyad, gecikmeli_iade (cezalı kayıt sayısı), toplam_ceza,
    odenmemis (bu cezaların henüz ödenmemiş kısmı, TL)
    """
    kosul, parametreler = _aralik_kosulu(baslangic, bitis, sutun="o.iade_tarihi")
    return baglanti.execute(
        f"""SELECT u.id, u.ad, u.soyad,
                   COUNT(*) AS gecikmeli_iade, SUM(o.ceza) AS toplam_ceza,
                   SUM(CASE WHEN o.ceza_odendi = 0 THEN o.ceza ELSE 0 END) AS odenmemis
            FROM odunc o JOIN uyeler u ON u.id = o.uye_id
            WHERE o.ceza > 0 AND {kosul}
            GROUP BY u.id
            ORDER BY toplam_ceza DESC, u.ad COLLATE TURKCE, u.soyad COLLATE TURKCE""",
        parametreler,
    ).fetchall()


def genel_ozet(baglanti, bugun=None):
    """Kütüphanenin anlık durumu (ana ekrandaki özet kartları için).

    Döndürdüğü sözlük: kitap_cesidi, toplam_kopya, raftaki, uyedeki, uye_sayisi,
    toplam_odunc, aktif_odunc, geciken, kesin_ceza, bekleyen_ceza, doluluk_yuzde,
    odenmemis_ceza (iadede yazılmış ama henüz ödenmemiş cezalar, TL)
    """
    bugun = _tarih(bugun)
    k = baglanti.execute(
        """SELECT COUNT(*) AS cesit, COALESCE(SUM(toplam_adet), 0) AS toplam,
                  COALESCE(SUM(mevcut_adet), 0) AS raftaki
           FROM kitaplar"""
    ).fetchone()
    o = baglanti.execute(
        """SELECT COUNT(*) AS toplam,
                  COALESCE(SUM(iade_tarihi IS NULL), 0) AS aktif,
                  COALESCE(SUM(ceza), 0) AS ceza,
                  COALESCE(SUM(CASE WHEN ceza_odendi = 0 THEN ceza ELSE 0 END), 0) AS odenmemis
           FROM odunc"""
    ).fetchone()
    uye_sayisi = baglanti.execute("SELECT COUNT(*) FROM uyeler").fetchone()[0]
    geciken = gecikme_raporu(baglanti, bugun)

    uyedeki = k["toplam"] - k["raftaki"]
    return {
        "kitap_cesidi": k["cesit"],
        "toplam_kopya": k["toplam"],
        "raftaki": k["raftaki"],
        "uyedeki": uyedeki,
        "uye_sayisi": uye_sayisi,
        "toplam_odunc": o["toplam"],
        "aktif_odunc": o["aktif"],
        "geciken": len(geciken),
        "kesin_ceza": o["ceza"],
        "bekleyen_ceza": sum(g["tahmini_ceza"] for g in geciken),
        "doluluk_yuzde": round(100 * uyedeki / k["toplam"], 1) if k["toplam"] else 0.0,
        "odenmemis_ceza": o["odenmemis"],
    }


if __name__ == "__main__":
    # Konsolda hızlı bakış (arayüz gelene kadar):  python -m services.rapor_servis
    # Önce `python seed.py` ile örnek veri yüklenmiş olmalı.
    from database import baglanti_al, tablolari_olustur

    with baglanti_al() as b:
        tablolari_olustur(b)
        o = genel_ozet(b)
        print("=== GENEL ÖZET ===")
        print(f"{o['kitap_cesidi']} kitap ({o['toplam_kopya']} kopya), {o['uye_sayisi']} üye")
        print(f"Rafta: {o['raftaki']}  |  Üyelerde: {o['uyedeki']} (%{o['doluluk_yuzde']})")
        print(f"Toplam ödünç: {o['toplam_odunc']}  |  Aktif: {o['aktif_odunc']}  |  Geciken: {o['geciken']}")
        print(f"Yazılan ceza: {o['kesin_ceza']:.2f} TL  |  Ödenmemiş: {o['odenmemis_ceza']:.2f} TL"
              f"  |  Bekleyen: {o['bekleyen_ceza']:.2f} TL")

        print("\n=== EN ÇOK OKUNAN 5 KİTAP ===")
        for i, k in enumerate(en_cok_okunan_kitaplar(b, limit=5), start=1):
            print(f"{i}. {k['baslik']} - {k['yazar']} ({k['okunma']} kez)")

        print("\n=== TÜR DAĞILIMI ===")
        for t in tur_dagilimi(b):
            print(f"{t['tur']:<18} {'█' * t['okunma']} {t['okunma']} (%{t['yuzde']})")

        print("\n=== EN AKTİF 5 ÜYE ===")
        for u in en_aktif_uyeler(b, limit=5):
            print(f"{u['ad']} {u['soyad']}: {u['okunma']} kitap, elinde {u['elindeki']}")

        print("\n=== GECİKMEDEKİ KİTAPLAR ===")
        for g in gecikme_raporu(b):
            print(f"{g['uye']} - {g['baslik']}: {g['gecikme_gunu']} gün, "
                  f"bugün iade ederse {g['tahmini_ceza']:.2f} TL")
