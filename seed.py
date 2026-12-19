"""Örnek veri: veritabanını sıfırlar ve kitap, üye, ödünç kayıtlarıyla doldurur.

Çalıştırma:  python seed.py
Tarihler bugüne göre hesaplanır; böylece gecikmiş kayıtlar her zaman gecikmiş görünür.
"""

from datetime import date, timedelta
from functools import lru_cache

from werkzeug.security import generate_password_hash

from database import baglanti_al, tablolari_olustur
from services.odunc_servis import ODUNC_SURESI_GUN, ceza_hesapla

# --- DEMO giriş hesapları ---
# DİKKAT: Bunlar sadece tanıtım (demo) içindir; parolalar herkesçe bilinir (README'de yazılı).
# Gerçek kullanımda bu hesapların parolaları değiştirilmeli ya da hesaplar silinmelidir.
# (kullanıcı adı, DEMO parola, rol, bağlı üyenin e-postası / yönetici için None)
DEMO_HESAPLAR = [
    ("yonetici", "yonetici123", "yonetici", None),
    ("ayse", "ayse123", "uye", "ayse.yilmaz@ornek.com"),
]

# Geçmiş cezaların hepsi ödenmiş sayılır; sadece bu kaydın cezası ödenmemiş kalır
# (ödenmemiş ceza ödünç vermeyi engeller; bunu göstermek için). (üye e-postası, kitap başlığı)
ODENMEMIS_CEZA = ("selin.koc@ornek.com", "Kar")

# (başlık, yazar, tür, yıl, açıklama, toplam adet)
KITAPLAR = [
    # --- Türk romanı ---
    ("Kürk Mantolu Madonna", "Sabahattin Ali", "Türk Romanı", 1943,
     "Berlin'de bir ressam kadına duyulan sessiz ve derin aşk; yalnızlık, içe kapanıklık ve kaybedilen fırsatlar üzerine duygusal bir roman.", 3),
    ("İçimizdeki Şeytan", "Sabahattin Ali", "Türk Romanı", 1940,
     "İstanbul'da kararsız bir gencin aşkı ve kendi zaaflarıyla hesaplaşması; insanın sorumluluktan kaçmak için suçu dışarıda araması.", 2),
    ("Kuyucaklı Yusuf", "Sabahattin Ali", "Türk Romanı", 1937,
     "Ege kasabasında öksüz büyüyen Yusuf'un aşkı ve adaletsizliğe karşı mücadelesi; taşra hayatı ve toplumsal eleştiri.", 2),
    ("Saatleri Ayarlama Enstitüsü", "Ahmet Hamdi Tanpınar", "Türk Romanı", 1961,
     "Saatleri ayarlamak için kurulan absürt bir kurum üzerinden modernleşme, bürokrasi ve doğu-batı arasında kalmışlık üzerine ironik bir hiciv.", 2),
    ("Huzur", "Ahmet Hamdi Tanpınar", "Türk Romanı", 1949,
     "İstanbul ve Boğaz atmosferinde geçen bir aşk; musiki, şiir, gelenek ve modernleşme arasında huzur arayan bir aydının iç dünyası.", 1),
    ("Tutunamayanlar", "Oğuz Atay", "Türk Romanı", 1972,
     "Topluma uyum sağlayamayan aydınların yalnızlığı; ironi, mizah ve deneysel anlatımla kimlik ve yabancılaşma sorgulaması.", 2),
    ("Tehlikeli Oyunlar", "Oğuz Atay", "Türk Romanı", 1973,
     "Gecekonduya çekilen bir adamın hayal ile gerçek arasında kurduğu oyunlar; yalnızlık, ironi ve kimlik bunalımı.", 1),
    ("İnce Memed", "Yaşar Kemal", "Türk Romanı", 1955,
     "Çukurova'da ağanın zulmüne başkaldırıp dağa çıkan bir gencin destansı hikâyesi; köy hayatı, adalet ve isyan.", 2),
    ("Kar", "Orhan Pamuk", "Türk Romanı", 2002,
     "Kar altında dünyadan kopan Kars'ta bir şairin tanık olduğu siyasi gerilimler; din, laiklik ve kimlik çatışması.", 2),
    ("Masumiyet Müzesi", "Orhan Pamuk", "Türk Romanı", 2008,
     "İstanbul'da varlıklı bir adamın uzak bir akrabasına duyduğu takıntılı aşk ve ona ait eşyaları biriktirerek kurduğu müze.", 1),
    ("Aylak Adam", "Yusuf Atılgan", "Türk Romanı", 1959,
     "Şehirde amaçsızca dolaşan, gerçek aşkı arayan yalnız bir adam; yabancılaşma, iç monolog ve modern bireyin boşluğu.", 1),
    ("Çalıkuşu", "Reşat Nuri Güntekin", "Türk Romanı", 1922,
     "Kırık bir aşkın ardından Anadolu'da öğretmenlik yapan genç bir kadının hikâyesi; aşk, fedakârlık ve taşra hayatı.", 2),

    # --- Dünya klasikleri ---
    ("Suç ve Ceza", "Fyodor Dostoyevski", "Dünya Klasikleri", 1866,
     "Yoksul bir öğrencinin işlediği cinayet sonrası yaşadığı vicdan azabı; ahlak, suçluluk ve kurtuluş üzerine psikolojik bir roman.", 3),
    ("Karamazov Kardeşler", "Fyodor Dostoyevski", "Dünya Klasikleri", 1880,
     "Bir babanın ölümü etrafında üç kardeşin inanç, ahlak ve özgür irade üzerine felsefi ve psikolojik çatışması.", 1),
    ("Anna Karenina", "Lev Tolstoy", "Dünya Klasikleri", 1878,
     "Rus aristokrasisinde yasak bir aşkın trajedisi; evlilik, toplum baskısı ve mutluluk arayışı.", 2),
    ("Sefiller", "Victor Hugo", "Dünya Klasikleri", 1862,
     "Eski bir mahkûmun kurtuluş ve iyilik yolculuğu; Fransa'da yoksulluk, adalet ve merhamet üzerine destansı bir roman.", 2),
    ("Dönüşüm", "Franz Kafka", "Dünya Klasikleri", 1915,
     "Bir sabah böceğe dönüşen bir adamın ailesinden dışlanması; yabancılaşma, yalnızlık ve absürt varoluş.", 3),
    ("Yabancı", "Albert Camus", "Dünya Klasikleri", 1942,
     "Annesinin ölümüne kayıtsız kalan ve bir cinayet işleyen bir adam; absürt felsefe, yabancılaşma ve anlamsızlık.", 2),
    ("Fareler ve İnsanlar", "John Steinbeck", "Dünya Klasikleri", 1937,
     "Büyük Buhran döneminde iki gezgin tarım işçisinin dostluğu ve kendi topraklarına sahip olma hayali.", 2),

    # --- Distopya / Bilim kurgu ---
    ("1984", "George Orwell", "Distopya", 1949,
     "Her şeyi gözetleyen totaliter bir devlette düşünce özgürlüğünü arayan bir adam; gözetim, propaganda ve baskı.", 3),
    ("Hayvan Çiftliği", "George Orwell", "Distopya", 1945,
     "Sahibine başkaldıran çiftlik hayvanlarının kurduğu düzenin yozlaşması; iktidar, devrim ve totalitarizm alegorisi.", 2),
    ("Cesur Yeni Dünya", "Aldous Huxley", "Distopya", 1932,
     "Genetik mühendislik ve haz ile kontrol edilen bir gelecek toplumu; bireysellik, özgürlük ve teknolojinin bedeli.", 2),
    ("Fahrenheit 451", "Ray Bradbury", "Distopya", 1953,
     "Kitapların yasaklanıp yakıldığı bir gelecekte bir itfaiyecinin uyanışı; sansür, bilgi ve özgür düşünce.", 2),
    ("Dune", "Frank Herbert", "Bilim Kurgu", 1965,
     "Çöl gezegeni Arrakis'te değerli bir baharat için verilen mücadele; uzay imparatorluğu, ekoloji, din ve siyaset.", 2),
    ("Vakıf", "Isaac Asimov", "Bilim Kurgu", 1951,
     "Çöken galaktik imparatorluğun geleceğini matematikle öngören bir bilim insanı; uzay, uygarlık ve tarih bilimi.", 2),
    ("Ben, Robot", "Isaac Asimov", "Bilim Kurgu", 1950,
     "Robot yasaları etrafında gelişen öyküler; yapay zeka, robotlar, mantık ve insan-makine ilişkisi.", 2),
    ("Otostopçunun Galaksi Rehberi", "Douglas Adams", "Bilim Kurgu", 1979,
     "Dünya yok edilince uzaya savrulan sıradan bir adamın komik maceraları; uzay yolculuğu, mizah ve absürt evren.", 2),

    # --- Fantastik ---
    ("Hobbit", "J.R.R. Tolkien", "Fantastik", 1937,
     "Huzurlu bir hobbitin cüceler ve bir büyücüyle ejderhanın hazinesine yaptığı yolculuk; macera, büyü ve cesaret.", 2),
    ("Yüzük Kardeşliği", "J.R.R. Tolkien", "Fantastik", 1954,
     "Karanlık efendinin yüzüğünü yok etmek için yola çıkan kardeşlik; Orta Dünya, büyü, dostluk ve epik macera.", 2),
    ("Rüzgârın Adı", "Patrick Rothfuss", "Fantastik", 2007,
     "Efsanevi bir büyücünün kendi hayatını anlatması; büyü okulu, müzik, macera ve gizem.", 1),

    # --- Polisiye ---
    ("Doğu Ekspresinde Cinayet", "Agatha Christie", "Polisiye", 1934,
     "Karda mahsur kalan bir trende işlenen cinayeti çözen dedektif Poirot; şüpheliler, ipuçları ve gizem.", 2),
    ("Ve Sonra Hiç Kalmadı", "Agatha Christie", "Polisiye", 1939,
     "Issız bir adaya davet edilen on kişinin birer birer öldürülmesi; gerilim, cinayet ve gizem.", 2),
    ("Baskerville'lerin Köpeği", "Arthur Conan Doyle", "Polisiye", 1902,
     "Dedektif Sherlock Holmes'un bir aileyi lanetleyen hayalet köpek efsanesini araştırması; cinayet, ipuçları ve gizem.", 2),
    ("Gülün Adı", "Umberto Eco", "Polisiye", 1980,
     "Orta Çağ'da bir manastırda işlenen gizemli cinayetleri araştıran bir keşiş; kütüphane, din ve dedektiflik.", 1),

    # --- Popüler bilim ---
    ("Sapiens", "Yuval Noah Harari", "Popüler Bilim", 2011,
     "İnsan türünün tarihine bilişsel, tarım ve bilim devrimleri üzerinden bakış; evrim, toplum ve uygarlık.", 2),
    ("Zamanın Kısa Tarihi", "Stephen Hawking", "Popüler Bilim", 1988,
     "Evrenin başlangıcı, kara delikler ve zamanın doğası üzerine herkes için anlaşılır bir fizik kitabı; uzay ve kozmoloji.", 2),
    ("Kozmos", "Carl Sagan", "Popüler Bilim", 1980,
     "Evrenin, yıldızların ve bilimin tarihine şiirsel bir yolculuk; uzay, astronomi ve insanın evrendeki yeri.", 1),
    ("Bencil Gen", "Richard Dawkins", "Popüler Bilim", 1976,
     "Evrimi genlerin bakış açısından anlatan bilim kitabı; doğal seçilim, biyoloji ve davranış.", 1),

    # --- Diğer ---
    ("Küçük Prens", "Antoine de Saint-Exupéry", "Çocuk / Masal", 1943,
     "Çölde mahsur kalan bir pilotun başka bir gezegenden gelen küçük bir prensle dostluğu; sevgi, dostluk ve hayal gücü.", 3),
    ("Simyacı", "Paulo Coelho", "Roman", 1988,
     "Hazine rüyasının peşinden çöle düşen bir çobanın yolculuğu; kader, hayaller ve kendini bulma.", 2),
]

# (ad, soyad, telefon, eposta, kaç gün önce kayıt oldu) — hepsi uydurmadır.
UYELER = [
    ("Ayşe", "Yılmaz", "0555 000 00 01", "ayse.yilmaz@ornek.com", 400),
    ("Mehmet", "Kaya", "0555 000 00 02", "mehmet.kaya@ornek.com", 380),
    ("Zeynep", "Demir", "0555 000 00 03", "zeynep.demir@ornek.com", 350),
    ("Ali", "Çelik", "0555 000 00 04", "ali.celik@ornek.com", 300),
    ("Elif", "Şahin", "0555 000 00 05", "elif.sahin@ornek.com", 280),
    ("Can", "Arslan", "0555 000 00 06", "can.arslan@ornek.com", 250),
    ("Selin", "Koç", "0555 000 00 07", "selin.koc@ornek.com", 200),
    ("Burak", "Aydın", "0555 000 00 08", "burak.aydin@ornek.com", 150),
    ("Deniz", "Öztürk", "0555 000 00 09", "deniz.ozturk@ornek.com", 60),
    ("Emre", "Yıldız", "0555 000 00 10", "emre.yildiz@ornek.com", 5),  # yeni üye, hiç okumadı
]

# (üye eposta, kitap başlığı, kaç gün önce verildi, kaç gün önce iade edildi / None = hâlâ üyede)
# Her üyenin geçmişi belli bir türe yoğunlaşıyor; öneri sistemi bunu kullanacak.
ODUNCLER = [
    # Ayşe — Türk romanı sever
    ("ayse.yilmaz@ornek.com", "Kürk Mantolu Madonna", 200, 190),
    ("ayse.yilmaz@ornek.com", "Tutunamayanlar", 170, 158),
    ("ayse.yilmaz@ornek.com", "Saatleri Ayarlama Enstitüsü", 140, 120),   # 6 gün geç → ceza
    ("ayse.yilmaz@ornek.com", "Aylak Adam", 60, 50),
    ("ayse.yilmaz@ornek.com", "İçimizdeki Şeytan", 5, None),              # süresi dolmadı

    # Mehmet — bilim kurgu / distopya
    ("mehmet.kaya@ornek.com", "1984", 220, 210),
    ("mehmet.kaya@ornek.com", "Dune", 180, 170),
    ("mehmet.kaya@ornek.com", "Vakıf", 120, 110),
    ("mehmet.kaya@ornek.com", "Cesur Yeni Dünya", 90, 80),
    ("mehmet.kaya@ornek.com", "Otostopçunun Galaksi Rehberi", 25, None),  # 11 gün gecikmede

    # Zeynep — polisiye
    ("zeynep.demir@ornek.com", "Doğu Ekspresinde Cinayet", 150, 140),
    ("zeynep.demir@ornek.com", "Baskerville'lerin Köpeği", 100, 95),
    ("zeynep.demir@ornek.com", "Ve Sonra Hiç Kalmadı", 10, None),

    # Ali — dünya klasikleri / varoluşçuluk
    ("ali.celik@ornek.com", "Suç ve Ceza", 210, 190),                     # 6 gün geç → ceza
    ("ali.celik@ornek.com", "Dönüşüm", 160, 155),
    ("ali.celik@ornek.com", "Yabancı", 130, 125),
    ("ali.celik@ornek.com", "Karamazov Kardeşler", 40, None),             # 26 gün gecikmede

    # Elif — fantastik
    ("elif.sahin@ornek.com", "Hobbit", 120, 110),
    ("elif.sahin@ornek.com", "Yüzük Kardeşliği", 100, 85),                # 1 gün geç → ceza
    ("elif.sahin@ornek.com", "Küçük Prens", 30, 25),

    # Can — popüler bilim
    ("can.arslan@ornek.com", "Sapiens", 110, 100),
    ("can.arslan@ornek.com", "Zamanın Kısa Tarihi", 80, 70),
    ("can.arslan@ornek.com", "Kozmos", 20, None),                         # 6 gün gecikmede

    # Selin — Türk romanı + klasik
    ("selin.koc@ornek.com", "Kuyucaklı Yusuf", 150, 140),
    ("selin.koc@ornek.com", "Kar", 120, 105),                             # 1 gün geç → ceza (ödenmedi)
    ("selin.koc@ornek.com", "Suç ve Ceza", 70, 60),
    ("selin.koc@ornek.com", "Anna Karenina", 8, None),

    # Burak — distopya
    ("burak.aydin@ornek.com", "1984", 90, 80),
    ("burak.aydin@ornek.com", "Hayvan Çiftliği", 60, 55),
    ("burak.aydin@ornek.com", "Fahrenheit 451", 3, None),

    # Deniz — az okuyan üye
    ("deniz.ozturk@ornek.com", "Simyacı", 40, 30),

    # Emre — yeni üye, kaydı yok (öneri sistemi bu durumda ne yapmalı? 5. aşamada bakacağız)
]


def veri_yukle(baglanti, bugun=None):
    """Tabloları boşaltır ve örnek verileri ekler."""
    bugun = bugun or date.today()

    # Önce ödünç ve hesaplar (kitap ve üyelere bağlı oldukları için), sonra diğerleri silinir.
    baglanti.executescript(
        """
        DELETE FROM kullanicilar;
        DELETE FROM odunc;
        DELETE FROM kitaplar;
        DELETE FROM uyeler;
        DELETE FROM sqlite_sequence;  -- id sayaçlarını sıfırla
        """
    )

    for sira, (baslik, yazar, tur, yil, aciklama, adet) in enumerate(KITAPLAR, start=1):
        baglanti.execute(
            """INSERT INTO kitaplar (isbn, baslik, yazar, tur, yil, aciklama, toplam_adet, mevcut_adet)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (f"ORNEK-{sira:04d}", baslik, yazar, tur, yil, aciklama, adet, adet),
        )

    for ad, soyad, telefon, eposta, gun_once in UYELER:
        baglanti.execute(
            "INSERT INTO uyeler (ad, soyad, telefon, eposta, kayit_tarihi) VALUES (?, ?, ?, ?, ?)",
            (ad, soyad, telefon, eposta, (bugun - timedelta(days=gun_once)).isoformat()),
        )

    # Başlık ve e-postadan id bulmak için sözlükler
    kitap_id = {r["baslik"]: r["id"] for r in baglanti.execute("SELECT id, baslik FROM kitaplar")}
    uye_id = {r["eposta"]: r["id"] for r in baglanti.execute("SELECT id, eposta FROM uyeler")}

    for eposta, baslik, verilis_gun_once, iade_gun_once in ODUNCLER:
        verilis = bugun - timedelta(days=verilis_gun_once)
        son_teslim = verilis + timedelta(days=ODUNC_SURESI_GUN)
        iade = None if iade_gun_once is None else bugun - timedelta(days=iade_gun_once)

        ceza = ceza_hesapla(son_teslim, iade) if iade is not None else 0.0
        odendi = 1 if ceza > 0 and (eposta, baslik) != ODENMEMIS_CEZA else 0

        baglanti.execute(
            """INSERT INTO odunc (kitap_id, uye_id, verilis_tarihi, son_teslim, iade_tarihi,
                                  ceza, ceza_odendi)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (kitap_id[baslik], uye_id[eposta], verilis.isoformat(), son_teslim.isoformat(),
             iade.isoformat() if iade else None, ceza, odendi),
        )

    # Hâlâ üyede olan kitaplar rafta değil: mevcut adedi düş.
    baglanti.execute(
        """UPDATE kitaplar
           SET mevcut_adet = toplam_adet - (
               SELECT COUNT(*) FROM odunc
               WHERE odunc.kitap_id = kitaplar.id AND odunc.iade_tarihi IS NULL
           )"""
    )

    for kullanici_adi, sifre, rol, eposta in DEMO_HESAPLAR:
        baglanti.execute(
            """INSERT INTO kullanicilar (kullanici_adi, sifre_hash, rol, uye_id, olusturma_tarihi)
               VALUES (?, ?, ?, ?, ?)""",
            (kullanici_adi, _demo_hash(sifre), rol, uye_id[eposta] if eposta else None,
             bugun.isoformat()),
        )
    baglanti.commit()


@lru_cache(maxsize=None)
def _demo_hash(sifre):
    """Parola özetini bir kez hesaplar (testlerde veri_yukle defalarca çağrılır, hızlı kalsın)."""
    return generate_password_hash(sifre)


if __name__ == "__main__":
    with baglanti_al() as b:
        tablolari_olustur(b)
        veri_yukle(b)
        for tablo in ("kitaplar", "uyeler", "odunc", "kullanicilar"):
            sayi = b.execute(f"SELECT COUNT(*) FROM {tablo}").fetchone()[0]
            print(f"{tablo}: {sayi} kayıt")
