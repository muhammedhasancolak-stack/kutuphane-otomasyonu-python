# Veritabanı Tasarımı (SQLite)

Tablolar `database.py` içindeki `tablolari_olustur()` fonksiyonunda oluşturulur.

## Tablolar

**kitaplar**

| Alan | Açıklama |
|---|---|
| id | Birincil anahtar |
| isbn | Benzersiz (boş olabilir) |
| baslik, yazar | Zorunlu |
| tur, yil, aciklama | İsteğe bağlı. `aciklama` öneri sisteminde (TF-IDF) kullanılacak |
| toplam_adet | Kütüphanedeki toplam kopya |
| mevcut_adet | Rafta duran kopya. `0 <= mevcut_adet <= toplam_adet` kısıtı vardır |

**uyeler**

| Alan | Açıklama |
|---|---|
| id | Birincil anahtar |
| ad, soyad | Zorunlu |
| telefon | İsteğe bağlı |
| eposta | Benzersiz (boş olabilir) |
| kayit_tarihi | Varsayılan: bugün |

**odunc**

| Alan | Açıklama |
|---|---|
| id | Birincil anahtar |
| kitap_id | → `kitaplar.id` |
| uye_id | → `uyeler.id` |
| verilis_tarihi | `YYYY-MM-DD` |
| son_teslim | Veriliş + 14 gün |
| iade_tarihi | `NULL` ise kitap hâlâ üyede |
| ceza | Gecikilen gün × 5 TL (iade anında hesaplanır) |

## İlişkiler

Bir üye birden fazla kitap ödünç alabilir; bir kitap zaman içinde birden fazla üye
tarafından ödünç alınabilir. Bu çoka-çok ilişki `odunc` tablosu üzerinden kurulur.
Yabancı anahtar kontrolü `PRAGMA foreign_keys = ON` ile açıktır.

## Stok mantığı

- Ödünç verilince `mevcut_adet` 1 azalır, iade alınınca 1 artar.
- `toplam_adet` güncellenince `mevcut_adet`, üyedeki kopya sayısı korunarak yeniden hesaplanır.
