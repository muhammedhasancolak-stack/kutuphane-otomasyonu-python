# Akış Diyagramları

> Proje planından (`kutuphane-proje-plani.pdf`) alınmıştır. Ödünç ve iade akışları
> `services/odunc_servis.py` içinde uygulanmıştır. Ödünç vermede ayrıca iki kural daha
> kontrol edilir: üye aynı anda en fazla 3 kitap alabilir ve aynı kitabı iade etmeden
> tekrar alamaz. Giriş ekranı henüz planlanmamıştır.

## 1. Genel Sistem Akışı

```
[BAŞLA]
   |
   v
[Giriş Yap]
   |
   v
<Giriş başarılı mı?> --Hayır--> [Hata mesajı] --> [Giriş Yap]
   |
  Evet
   v
[Ana Menü]
   |
   +--> [Kitap İşlemleri] ----> Ekle / Sil / Güncelle / Ara
   +--> [Üye İşlemleri] ------> Ekle / Sil / Güncelle
   +--> [Ödünç / İade] -------> (2. ve 3. akış)
   +--> [Raporlar]
   +--> [Yapay Zeka Önerileri]
   +--> [Çıkış]
   |
   v
[BİTİR]
```

## 2. Ödünç Verme Akışı

```
[Üye ve kitap seç]
   |
   v
<Üye kayıtlı mı?> --Hayır--> [Üye kaydı oluştur]
   |
  Evet
   v
<Kitap rafta var mı?> --Hayır--> ["Stokta yok" uyarısı] --> [Ana Menü]
   |
  Evet
   v
<Üyenin geciken kitabı var mı?> --Evet--> [Uyarı: önce iade/ceza] --> [Ana Menü]
   |
  Hayır
   v
[Ödünç kaydı oluştur]
   |
   v
[Stoğu 1 azalt]
   |
   v
[Son teslim tarihini belirle]
   |
   v
[Onay mesajı] --> [Ana Menü]
```

## 3. İade Akışı

```
[Ödünç kaydını seç]
   |
   v
[İade tarihini kaydet]
   |
   v
<Teslim tarihi geçmiş mi?> --Evet--> [Ceza hesapla ve kaydet]
   |                                        |
  Hayır                                     |
   v                                        v
[Stoğu 1 artır] <---------------------------+
   |
   v
[Onay mesajı] --> [Ana Menü]
```
