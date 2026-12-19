import pytest

from services import oneri_servis as on
from services import uye_servis as us


def _uye_id(b, eposta):
    return b.execute("SELECT id FROM uyeler WHERE eposta = ?", (eposta,)).fetchone()["id"]


def _kitap_id(b, baslik):
    return b.execute("SELECT id FROM kitaplar WHERE baslik = ?", (baslik,)).fetchone()["id"]


def _okunanlar(b, uye_id):
    return {r[0] for r in b.execute("SELECT kitap_id FROM odunc WHERE uye_id = ?", (uye_id,))}


# --- Kişisel öneri ---

@pytest.mark.parametrize("eposta, beklenen_tur", [
    ("ayse.yilmaz@ornek.com", "Türk Romanı"),
    ("elif.sahin@ornek.com", "Fantastik"),
    ("can.arslan@ornek.com", "Popüler Bilim"),
    ("ali.celik@ornek.com", "Dünya Klasikleri"),
])
def test_ilk_oneri_okunan_ture_uygun(dolu_db, eposta, beklenen_tur):
    oneriler = on.kitap_oner(dolu_db, _uye_id(dolu_db, eposta))
    assert oneriler[0]["tur"] == beklenen_tur


def test_okunan_kitaplar_onerilmez(dolu_db):
    for uye in dolu_db.execute("SELECT id FROM uyeler"):
        okunan = _okunanlar(dolu_db, uye["id"])
        onerilen = {o["id"] for o in on.kitap_oner(dolu_db, uye["id"], limit=10)}
        assert not okunan & onerilen


def test_oneriler_puana_gore_sirali_ve_tekrarsiz(dolu_db):
    oneriler = on.kitap_oner(dolu_db, _uye_id(dolu_db, "mehmet.kaya@ornek.com"), limit=8)
    benzerlik = [o["puan"] for o in oneriler if o["puan"] > 0]
    assert benzerlik == sorted(benzerlik, reverse=True)
    assert len({o["id"] for o in oneriler}) == len(oneriler)


def test_limit_ve_neden(dolu_db):
    oneriler = on.kitap_oner(dolu_db, _uye_id(dolu_db, "ayse.yilmaz@ornek.com"), limit=2)
    assert len(oneriler) == 2
    assert "okuduğunuz için" in oneriler[0]["neden"]


def test_sadece_raftakiler(dolu_db):
    selin = _uye_id(dolu_db, "selin.koc@ornek.com")
    # Karamazov Kardeşler Selin'e uygun ama tek kopyası Ali'de.
    assert "Karamazov Kardeşler" in [o["baslik"] for o in on.kitap_oner(dolu_db, selin)]
    raftakiler = on.kitap_oner(dolu_db, selin, sadece_raftakiler=True, limit=10)
    assert raftakiler and all(o["rafta"] for o in raftakiler)
    assert "Karamazov Kardeşler" not in [o["baslik"] for o in raftakiler]


def test_yeni_uyeye_populer_kitaplar(dolu_db):
    emre = _uye_id(dolu_db, "emre.yildiz@ornek.com")  # hiç kitap almamış
    oneriler = on.kitap_oner(dolu_db, emre, limit=2)
    assert [o["baslik"] for o in oneriler] == ["1984", "Suç ve Ceza"]
    assert all(o["neden"].startswith("Popüler") for o in oneriler)


def test_az_benzer_kitap_varsa_populerle_tamamlanir(dolu_db):
    deniz = _uye_id(dolu_db, "deniz.ozturk@ornek.com")  # sadece Simyacı okumuş
    oneriler = on.kitap_oner(dolu_db, deniz, limit=10)
    assert len(oneriler) == 10
    assert any(o["neden"].startswith("Popüler") for o in oneriler)


def test_olmayan_uye(dolu_db):
    with pytest.raises(ValueError, match="Üye bulunamadı"):
        on.kitap_oner(dolu_db, 999)


def test_bos_kutuphanede_oneri_bos(bos_db):
    uid = us.uye_ekle(bos_db, "Ayşe", "Yılmaz")
    assert on.kitap_oner(bos_db, uid) == []


# --- Benzer kitaplar ---

def test_benzer_kitaplar(dolu_db):
    benzerler = on.benzer_kitaplar(dolu_db, _kitap_id(dolu_db, "Hobbit"), limit=2)
    assert benzerler[0]["baslik"] == "Yüzük Kardeşliği"
    assert all(b["baslik"] != "Hobbit" for b in benzerler)
    assert "Hobbit" in benzerler[0]["neden"]


def test_ayni_yazarin_kitaplari_benzer_cikar(dolu_db):
    benzerler = on.benzer_kitaplar(dolu_db, _kitap_id(dolu_db, "Kürk Mantolu Madonna"), limit=3)
    assert "Sabahattin Ali" in [b["yazar"] for b in benzerler]


def test_benzer_olmayan_kitap(dolu_db):
    with pytest.raises(ValueError):
        on.benzer_kitaplar(dolu_db, 999)


# --- Akıllı arama ---

@pytest.mark.parametrize("sorgu, beklenen", [
    ("yapay zeka robot", "Ben, Robot"),
    ("cinayet dedektif", "Doğu Ekspresinde Cinayet"),
    ("uzay yolculuğu", "Otostopçunun Galaksi Rehberi"),
    ("EJDERHA hazinesi", "Hobbit"),  # büyük harf ve ek almış kelimeler
])
def test_akilli_ara_ilk_sonuc(dolu_db, sorgu, beklenen):
    assert on.akilli_ara(dolu_db, sorgu)[0]["baslik"] == beklenen


def test_akilli_ara_ekleri_tolere_eder(dolu_db):
    # Açıklamada "dedektiflik" geçiyor; "dedektif" araması onu da bulmalı.
    assert "Gülün Adı" in [s["baslik"] for s in on.akilli_ara(dolu_db, "dedektif", limit=5)]


def test_akilli_ara_alakasiz_sorgu_bos(dolu_db):
    assert on.akilli_ara(dolu_db, "qqqxxx") == []


def test_akilli_ara_bos_sorgu_reddedilir(dolu_db):
    with pytest.raises(ValueError):
        on.akilli_ara(dolu_db, "   ")


def test_akilli_ara_bos_kutuphane(bos_db):
    assert on.akilli_ara(bos_db, "uzay") == []
