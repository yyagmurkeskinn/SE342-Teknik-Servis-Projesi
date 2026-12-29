# Final değişiklikleri ve kabul kriterleri
## Vize devamı
FR-01–FR-08, vize gereksinim belgesindeki aktörler ve iş kuralları korunarak HTTP uygulamasına geçirildi. Altı tablo ve 17 SQLite trigger korunmuştur. Yeni uygulama adımları sunucu tarafında rol, kayıt sahipliği ve mevcut durum doğrulamalarından geçer. Para tutarları için 0,01–99.999.999,99 TL (iki ondalık) doğrulama sınırı tercih edildi.

## Tek yeni modül: Kurallı uyarı (seçenek 3)

**FR-09 – Yüksek tutarlı bekleyen teklif uyarısı.** Kullanıcının görmeye yetkili olduğu bir talep için teklif tutarı en az 2500 TL, teklif durumu Müşteri Kararı Bekleniyor ve talep durumu Teklif Onayı Bekleniyor olduğunda uygulama uyarı göstermelidir.
- AC-09.1: 2499,99 TL için yok; 2500,00 ve 2500,01 için var.
- AC-09.2: Kabul/ret edilmiş teklif için tutardan bağımsız uyarı yok.
- AC-09.3: Müşteri kendi, teknisyen kendisine atanmış; görevli tüm görünür taleplerin uyarılarını görür.
- TC-16, TC-17, TC-18, TC-21.

**FR-10 – Uyarının güncel veriye göre kaldırılması.** Teklif kararı değiştiğinde uyarı yeniden değerlendirilmelidir; kabul/ret sonrası koşul sağlanmıyorsa ekranda görünmemelidir.
- AC-10.1: Kabul ve ret sonrasında aynı talebin uyarısı kaybolur.
- AC-10.2: Hiç uygun kayıt yoksa uyarı bölümü hiç gösterilmez.
- AC-10.3: Yeni uygun teklif oluşturulunca ilk yeniden çizimde görünür; ek uyarı tablosuna gerek yoktur.
- TC-19, TC-20, TC-25.

## Tasarım değişikliği
Uyarı veritabanına yeni tablo eklemeyen türetilmiş bir görünümdür. FIYAT_TEKLIFI.tutar / durum ile SERVIS_TALEBI.durum okunur. Kullanıcı görünürlüğü CIHAZ.musteri_id veya SERVIS_TALEBI.teknisyen_id üzerinden sınırlandırılır. Mevcut ERD'nin varlıkları ve ilişkileri değişmez. Modül teklifi kabul/ret etmez; yalnızca duruma göre bilgi verir.

## İzlenebilirlik
| Gereksinim | Mevcut Jira | Kod | Test |
|---|---|---|---|
| FR-01 | TSTS-9 | operate/create | TC-01, TC-25 |
| FR-02 | TSTS-10 | operate/assign | TC-02, TC-15, TC-25 |
| FR-03 | TSTS-11 | operate/diagnose | TC-04, TC-05, TC-25 |
| FR-04 | TSTS-12 | operate/quote | TC-06, TC-07, TC-08, TC-26 |
| FR-05 | TSTS-13 | operate/decide | TC-09, TC-10, TC-11, TC-25 |
| FR-06 | TSTS-14 | operate/start | TC-03, TC-10, TC-12, TC-25 |
| FR-07 | TSTS-15 | operate/finish | TC-12, TC-25 |
| FR-08 | TSTS-16 | operate/deliver | TC-12, TC-13, TC-14, TC-25 |
| FR-09 | Yeni kayıt (Jira'da oluşturulacak) | alerts.py / render | TC-16–18, TC-21 |
| FR-10 | Yeni kayıt (Jira'da oluşturulacak) | alerts.py / render | TC-19, TC-20, TC-25 |

Eski Jira kimlikleri vize çalışma kayıtlarından alınmıştır; güncel Jira erişimi ve yeni kayıt ID'leri canlı Jira üzerinde doğrulanmalıdır.
