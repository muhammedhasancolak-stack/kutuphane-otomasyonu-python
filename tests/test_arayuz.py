"""Arayüz testleri: düğmelere basılmış gibi işlemleri çalıştırıp sonuçları kontrol eder.

Mesaj kutuları (messagebox) gerçek pencere açmasın diye kayıt tutan sahteleriyle değiştirilir.
Ekran olmayan ortamlarda (Tkinter yoksa ya da pencere açılamıyorsa) testler atlanır.
"""

import pytest

tk = pytest.importorskip("tkinter")

from services import odunc_servis  # noqa: E402


@pytest.fixture
def mesajlar(monkeypatch):
    """Gösterilen mesaj kutularını kaydeder; onay sorularına 'Evet' der."""
    kayit = []
    from tkinter import messagebox

    for tur in ("showinfo", "showwarning", "showerror"):
        monkeypatch.setattr(messagebox, tur, lambda baslik, metin, _t=tur, **_: kayit.append((_t, metin)))
    monkeypatch.setattr(messagebox, "askyesno", lambda *a, **k: True)
    return kayit


@pytest.fixture
def app(dolu_db, mesajlar):
    from ui.uygulama import Uygulama
    try:
        uygulama = Uygulama(dolu_db)
    except tk.TclError:
        pytest.skip("Ekran yok, arayüz testleri atlandı.")
    uygulama.withdraw()
    uygulama.update()
    yield uygulama
    uygulama.destroy()


def _sekme(app, sinif_adi):
    return next(s for s in app.sekmeler if type(s).__name__ == sinif_adi)


def _id(db, sql, *parametre):
    return db.execute(sql, parametre).fetchone()[0]


def test_tum_sekmeler_acilir_ve_yenilenir(app):
    for i, sekme in enumerate(app.sekmeler):
        app.defter.select(i)
        app.update()
        sekme.yenile()
    assert _sekme(app, "KitaplarSekmesi").tablo.satir_sayisi() == 40
    assert _sekme(app, "UyelerSekmesi").tablo.satir_sayisi() == 10
    assert _sekme(app, "OduncSekmesi").tablo.satir_sayisi() == 7


def test_kitap_ekle_ve_bos_baslik_hatasi(app, mesajlar, dolu_db):
    sekme = _sekme(app, "KitaplarSekmesi")
    sekme.form.degiskenler["yazar"].set("Yazar")
    sekme.ekle()
    assert mesajlar[-1] == ("showerror", "Başlık ve yazar boş bırakılamaz.")

    sekme.form.degiskenler["baslik"].set("Yeni Kitap")
    sekme.form.degiskenler["toplam_adet"].set("iki")
    sekme.ekle()
    assert mesajlar[-1] == ("showerror", "Toplam adet bir tam sayı olmalı.")

    sekme.form.degiskenler["toplam_adet"].set("2")
    sekme.ekle()
    assert sekme.tablo.satir_sayisi() == 41
    assert _id(dolu_db, "SELECT toplam_adet FROM kitaplar WHERE baslik = 'Yeni Kitap'") == 2


def test_normal_ve_akilli_arama(app):
    sekme = _sekme(app, "KitaplarSekmesi")
    sekme.arama.set("orwell")
    assert sekme.tablo.satir_sayisi() == 2
    sekme.akilli.set(True)
    sekme.arama.set("yapay zeka robot")
    ilk = sekme.tablo.agac.get_children()[0]
    assert sekme.tablo.agac.item(ilk, "values")[0] == "Ben, Robot"


def test_odunc_ver_ve_iade(app, mesajlar, dolu_db):
    sekme = _sekme(app, "OduncSekmesi")
    emre = _id(dolu_db, "SELECT id FROM uyeler WHERE ad = 'Emre'")
    dune = _id(dolu_db, "SELECT id FROM kitaplar WHERE baslik = 'Dune'")
    sekme.uye_kutusu.set(dict(sekme.uye_kutusu._secenekler)[emre])
    sekme.kitap_kutusu.set(dict(sekme.kitap_kutusu._secenekler)[dune])
    sekme.odunc_ver()
    assert mesajlar[-1][0] == "showinfo" and "Dune" in mesajlar[-1][1]
    assert sekme.tablo.satir_sayisi() == 8

    # Yeni kayıt seçili geliyor; zamanında iade → cezasız
    sekme.iade_al()
    assert mesajlar[-1] == ("showinfo", "Kitap zamanında iade edildi, ceza yok.")
    assert sekme.tablo.satir_sayisi() == 7


def test_gecikmeli_iade_ceza_gosterir(app, mesajlar, dolu_db):
    sekme = _sekme(app, "OduncSekmesi")
    kayit = _id(dolu_db, "SELECT o.id FROM odunc o JOIN kitaplar k ON k.id = o.kitap_id "
                         "WHERE k.baslik = 'Karamazov Kardeşler' AND o.iade_tarihi IS NULL")
    sekme.tablo.sec(kayit)
    sekme.iade_al()
    tur, metin = mesajlar[-1]
    assert tur == "showwarning"
    assert "26 gün" in metin and "130,00 TL" in metin


def test_gecikmeli_uyeye_odunc_verilmez(app, mesajlar, dolu_db):
    sekme = _sekme(app, "OduncSekmesi")
    ali = _id(dolu_db, "SELECT id FROM uyeler WHERE ad = 'Ali'")
    sekme.uye_kutusu.set(dict(sekme.uye_kutusu._secenekler)[ali])
    sekme.kitap_kutusu.set(sekme.kitap_kutusu._secenekler[0][1])
    sekme.odunc_ver()
    assert mesajlar[-1][0] == "showerror" and "gecikmiş" in mesajlar[-1][1]


def test_secim_yapmadan_islem_uyarir(app, mesajlar):
    _sekme(app, "OduncSekmesi").iade_al()
    assert mesajlar[-1] == ("showerror", "Önce listeden iade edilecek kaydı seçin.")
    _sekme(app, "UyelerSekmesi").sil()
    assert mesajlar[-1] == ("showerror", "Önce listeden bir üye seçin.")


def test_uye_secince_gecmis_gorunur(app, dolu_db):
    sekme = _sekme(app, "UyelerSekmesi")
    ayse = _id(dolu_db, "SELECT id FROM uyeler WHERE ad = 'Ayşe'")
    sekme.tablo.sec(ayse)
    sekme.secildi(ayse)
    assert sekme.gecmis.satir_sayisi() == 5
    assert "30,00 TL" in sekme.gecmis_cerceve.cget("text")


def test_uye_sekmesinden_ceza_tahsil(app, mesajlar, dolu_db):
    sekme = _sekme(app, "UyelerSekmesi")
    kayit = dolu_db.execute(
        "SELECT id, uye_id FROM odunc WHERE ceza > 0 AND ceza_odendi = 0").fetchone()
    sekme.tablo.sec(kayit["uye_id"])
    sekme.secildi(kayit["uye_id"])
    assert "ödenmemiş" in sekme.gecmis_cerceve.cget("text")

    sekme.ceza_tahsil()                                  # seçim yok → uyarı
    assert mesajlar[-1][0] == "showerror"

    sekme.gecmis.sec(kayit["id"])
    sekme.ceza_tahsil()
    assert dolu_db.execute("SELECT ceza_odendi FROM odunc WHERE id = ?",
                           (kayit["id"],)).fetchone()[0] == 1
    assert "ödenmemiş" not in sekme.gecmis_cerceve.cget("text")


def test_raporlar_ve_hatali_tarih(app, mesajlar):
    sekme = _sekme(app, "RaporlarSekmesi")
    assert sekme.kart_degerleri["geciken"].cget("text") == "3"
    for ad in ("Tür dağılımı", "Gecikmedeki kitaplar", "Hiç okunmayan kitaplar"):
        sekme.secili_rapor.set(ad)
        sekme.raporu_goster()
        assert sekme.tablo.satir_sayisi() > 0
    sekme.baslangic.set("2026-12-01")
    sekme.secili_rapor.set("En çok okunan kitaplar")
    sekme.raporu_goster()
    assert mesajlar[-1][0] == "showerror" and "GG.AA.YYYY" in mesajlar[-1][1]


def test_oneriden_odunc_ver(app, mesajlar, dolu_db):
    sekme = _sekme(app, "OnerilerSekmesi")
    elif_ = _id(dolu_db, "SELECT id FROM uyeler WHERE ad = 'Elif'")
    sekme.uye_kutusu.set(dict(sekme.uye_kutusu._secenekler)[elif_])
    sekme.onerileri_goster()
    ilk = int(sekme.tablo.agac.get_children()[0])
    sekme.tablo.sec(ilk)
    sekme.odunc_ver()
    assert mesajlar[-1][0] == "showinfo"
    assert ilk in [k["kitap_id"] for k in odunc_servis.uyenin_elindeki_kitaplar(dolu_db, elif_)]
    # Ödünç alınan kitap artık önerilmez
    assert str(ilk) not in sekme.tablo.agac.get_children()
