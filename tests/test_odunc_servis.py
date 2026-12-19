from datetime import date, timedelta
from types import SimpleNamespace

import pytest

from services import kitap_servis as ks
from services import odunc_servis as os_
from services import uye_servis as us

GUN = date(2026, 12, 1)  # Testlerde "bugün" olarak kullanılan sabit tarih


@pytest.fixture
def db(bos_db):
    """1 kopyalık bir kitap, 3 kopyalık bir kitap ve iki üye.

    db.b bağlantıdır; db.tek, db.cok, db.ayse, db.mehmet kayıtların id'leridir.
    """
    return SimpleNamespace(
        b=bos_db,
        tek=ks.kitap_ekle(bos_db, "Tek Kopya", "Yazar A", adet=1),
        cok=ks.kitap_ekle(bos_db, "Çok Kopya", "Yazar B", adet=3),
        ayse=us.uye_ekle(bos_db, "Ayşe", "Yılmaz"),
        mehmet=us.uye_ekle(bos_db, "Mehmet", "Kaya"),
    )


def _mevcut(db, kitap_id):
    return ks.kitap_getir(db.b, kitap_id)["mevcut_adet"]


# --- Ceza hesabı ---

@pytest.mark.parametrize("gecikme, beklenen", [(-3, 0), (0, 0), (1, 5.0), (6, 30.0)])
def test_ceza_hesapla(gecikme, beklenen):
    son_teslim = date(2026, 12, 15)
    assert os_.ceza_hesapla(son_teslim, son_teslim + timedelta(days=gecikme)) == beklenen


def test_ceza_hesapla_metin_tarih_kabul_eder():
    assert os_.ceza_hesapla("2026-12-15", "2026-12-17") == 10.0


# --- Ödünç verme ---

def test_odunc_ver_stogu_azaltir_ve_son_teslimi_belirler(db):
    oid = os_.odunc_ver(db.b, db.cok, db.ayse, bugun=GUN)
    kayit = os_.odunc_getir(db.b, oid)
    assert _mevcut(db, db.cok) == 2
    assert kayit["verilis_tarihi"] == "2026-12-01"
    assert kayit["son_teslim"] == (GUN + timedelta(days=os_.ODUNC_SURESI_GUN)).isoformat()
    assert kayit["iade_tarihi"] is None
    assert kayit["baslik"] == "Çok Kopya" and kayit["ad"] == "Ayşe"


def test_rafta_olmayan_kitap_verilemez(db):
    os_.odunc_ver(db.b, db.tek, db.ayse, bugun=GUN)
    with pytest.raises(ValueError, match="rafta yok"):
        os_.odunc_ver(db.b, db.tek, db.mehmet, bugun=GUN)
    assert _mevcut(db, db.tek) == 0


def test_olmayan_uye_veya_kitap(db):
    with pytest.raises(ValueError, match="Üye bulunamadı"):
        os_.odunc_ver(db.b, db.tek, 999, bugun=GUN)
    with pytest.raises(ValueError, match="Kitap bulunamadı"):
        os_.odunc_ver(db.b, 999, db.ayse, bugun=GUN)


def test_ayni_kitap_iade_edilmeden_tekrar_verilemez(db):
    os_.odunc_ver(db.b, db.cok, db.ayse, bugun=GUN)
    with pytest.raises(ValueError, match="zaten üyede"):
        os_.odunc_ver(db.b, db.cok, db.ayse, bugun=GUN)


def test_kitap_siniri(db):
    for i in range(os_.MAKS_KITAP):
        kid = ks.kitap_ekle(db.b, f"Kitap {i}", "Yazar")
        os_.odunc_ver(db.b, kid, db.ayse, bugun=GUN)
    with pytest.raises(ValueError, match=f"en fazla {os_.MAKS_KITAP}"):
        os_.odunc_ver(db.b, db.cok, db.ayse, bugun=GUN)


def test_gecikmis_kitabi_olan_uye_yeni_kitap_alamaz(db):
    os_.odunc_ver(db.b, db.tek, db.ayse, bugun=GUN)
    gec = GUN + timedelta(days=os_.ODUNC_SURESI_GUN + 1)
    with pytest.raises(ValueError, match="gecikmiş"):
        os_.odunc_ver(db.b, db.cok, db.ayse, bugun=gec)
    # Son teslim gününde henüz gecikmiş sayılmaz.
    son_gun = GUN + timedelta(days=os_.ODUNC_SURESI_GUN)
    os_.odunc_ver(db.b, db.cok, db.ayse, bugun=son_gun)


# --- İade ---

def test_zamaninda_iade_cezasiz_ve_stok_geri_gelir(db):
    oid = os_.odunc_ver(db.b, db.tek, db.ayse, bugun=GUN)
    ceza = os_.iade_al(db.b, oid, bugun=GUN + timedelta(days=10))
    assert ceza == 0
    assert _mevcut(db, db.tek) == 1
    assert os_.odunc_getir(db.b, oid)["iade_tarihi"] == "2026-12-11"


def test_son_gun_iade_cezasiz(db):
    oid = os_.odunc_ver(db.b, db.tek, db.ayse, bugun=GUN)
    assert os_.iade_al(db.b, oid, bugun=GUN + timedelta(days=os_.ODUNC_SURESI_GUN)) == 0


def test_gec_iade_ceza_kaydeder(db):
    oid = os_.odunc_ver(db.b, db.tek, db.ayse, bugun=GUN)
    ceza = os_.iade_al(db.b, oid, bugun=GUN + timedelta(days=os_.ODUNC_SURESI_GUN + 4))
    assert ceza == 4 * os_.GUNLUK_CEZA
    assert os_.odunc_getir(db.b, oid)["ceza"] == ceza


def test_iki_kez_iade_edilemez(db):
    oid = os_.odunc_ver(db.b, db.tek, db.ayse, bugun=GUN)
    os_.iade_al(db.b, oid, bugun=GUN)
    with pytest.raises(ValueError, match="zaten iade"):
        os_.iade_al(db.b, oid, bugun=GUN)
    assert _mevcut(db, db.tek) == 1  # stok iki kez artmamalı


def test_olmayan_kayit_iade_edilemez(db):
    with pytest.raises(ValueError, match="bulunamadı"):
        os_.iade_al(db.b, 999)


def test_veristen_once_iade_edilemez(db):
    oid = os_.odunc_ver(db.b, db.tek, db.ayse, bugun=GUN)
    with pytest.raises(ValueError, match="önce olamaz"):
        os_.iade_al(db.b, oid, bugun=GUN - timedelta(days=1))


def test_iade_sonrasi_kitap_tekrar_verilebilir(db):
    oid = os_.odunc_ver(db.b, db.tek, db.ayse, bugun=GUN)
    os_.iade_al(db.b, oid, bugun=GUN)
    os_.odunc_ver(db.b, db.tek, db.mehmet, bugun=GUN)
    assert _mevcut(db, db.tek) == 0


# --- Listeler ---

def test_aktif_ve_geciken_listeler(db):
    eski = os_.odunc_ver(db.b, db.tek, db.ayse, bugun=GUN)
    yeni = os_.odunc_ver(db.b, db.cok, db.mehmet, bugun=GUN + timedelta(days=10))
    kontrol_gunu = GUN + timedelta(days=os_.ODUNC_SURESI_GUN + 2)

    assert [k["id"] for k in os_.aktif_oduncler(db.b)] == [eski, yeni]
    geciken = os_.geciken_oduncler(db.b, bugun=kontrol_gunu)
    assert [k["id"] for k in geciken] == [eski]
    assert os_.gecikme_gunu(geciken[0], bugun=kontrol_gunu) == 2


def test_uye_gecmisi_ve_elindekiler(db):
    ilk = os_.odunc_ver(db.b, db.tek, db.ayse, bugun=GUN)
    os_.iade_al(db.b, ilk, bugun=GUN + timedelta(days=3))
    ikinci = os_.odunc_ver(db.b, db.cok, db.ayse, bugun=GUN + timedelta(days=5))

    assert [k["id"] for k in os_.uye_gecmisi(db.b, db.ayse)] == [ikinci, ilk]
    assert [k["id"] for k in os_.uyenin_elindeki_kitaplar(db.b, db.ayse)] == [ikinci]
    assert os_.uye_gecmisi(db.b, db.mehmet) == []


def test_kitap_gecmisi_eskiden_yeniye(db):
    ilk = os_.odunc_ver(db.b, db.tek, db.ayse, bugun=GUN)
    os_.iade_al(db.b, ilk, bugun=GUN + timedelta(days=2))
    ikinci = os_.odunc_ver(db.b, db.tek, db.mehmet, bugun=GUN + timedelta(days=4))

    gecmis = os_.kitap_gecmisi(db.b, db.tek)
    assert [k["id"] for k in gecmis] == [ilk, ikinci]
    assert gecmis[1]["ad"] == us.uye_getir(db.b, db.mehmet)["ad"]
    assert os_.kitap_gecmisi(db.b, db.cok) == []


def test_ornek_veride_gecikmeler_gorunur(dolu_db):
    # seed.py'deki 26, 11 ve 6 gün gecikmiş kayıtlar
    gunler = sorted(os_.gecikme_gunu(k) for k in os_.geciken_oduncler(dolu_db))
    assert gunler == [6, 11, 26]


def test_odunc_gecmisi_olan_kitap_silinemez(db):
    oid = os_.odunc_ver(db.b, db.tek, db.ayse, bugun=GUN)
    os_.iade_al(db.b, oid, bugun=GUN)
    with pytest.raises(ValueError, match="ödünç geçmişi"):
        ks.kitap_sil(db.b, db.tek)
