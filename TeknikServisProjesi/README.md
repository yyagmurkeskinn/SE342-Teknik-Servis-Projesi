
# Teknik Servis ve Tamir Takip Sistemi

## Öğrenci Bilgileri

- Ad Soyad: Yağmur Keskin
- Öğrenci Numarası: 230706027
- Ders: SE342 – Yazılım Testi ve Doğrulama
- Proje Türü: Bireysel

## Projenin Amacı

Arızalı cihazlar için servis talebi oluşturulması, teknisyen atanması, fiyat teklifi hazırlanması, müşteri onayının alınması, onarım ve teslim süreçlerinin takip edilmesidir.

## Projenin Kapsamı

Bu aşamada gereksinim analizi, Jira proje planlaması, UML diyagramları, veritabanı tasarımı, SQL sorguları ve statik inceleme çalışmaları gerçekleştirilmiştir.

Web veya mobil uygulama geliştirilmesi bu aşamanın kapsamında değildir.

## Kullanılan Teknolojiler ve Araçlar

- Visual Studio Code
- SQLite
- Jira
- UML ve ERD diyagramları
- Markdown
- ChatGPT

## Proje Dosyaları

- schema.sql: Veritabanı tabloları, ilişkiler, kısıtlar ve trigger kodları.
- seed.sql: Veritabanına eklenen örnek veriler.
- queries.sql: İstenen iki SQL sorgusu.
- sorgu_sonuclari.txt: SQL sorgularının çalışma sonuçları.
- Statik_Test_Raporu.md: Statik test yöntemleri, inceleme bulguları ve doğrulama sonuçları.
- README.md: Proje açıklaması ve çalıştırma talimatları.

## Proje Dokümanları ve Diyagramlar

- Gereksinim Analizi Dokümanı
- Use Case Diagram
- Sequence Diagram
- Activity Diagram
- ERD (Entity Relationship Diagram)

Bu dokümanlar Jira üzerindeki ilgili görevlere eklenmiştir.

## Veritabanını Çalıştırma

SQLite kurulu olmalıdır. Terminal üzerinden proje klasörüne girilir.

Daha önce oluşturulmamış, boş bir veritabanı için aşağıdaki komutlar sırasıyla çalıştırılır:

    sqlite3 -bail teknik_servis_yeni.db ".read schema.sql"
    sqlite3 -bail teknik_servis_yeni.db ".read seed.sql"
    sqlite3 -header -column teknik_servis_yeni.db ".read queries.sql"

SQLite üzerinde yabancı anahtar kontrollerinin kullanılabilmesi için ilgili bağlantıda PRAGMA foreign_keys = ON komutu çalıştırılmalıdır.

## Veritabanı Tabloları

- KULLANICI
- CIHAZ
- SERVIS_TALEBI
- FIYAT_TEKLIFI
- ONARIM
- TESLIM

Veritabanında toplam altı tablo bulunmaktadır. Örnek veri dosyası ile toplam 26 kayıt oluşturulmaktadır.

## Açık Servis Talebi Durumları

- Açık
- Atandı
- İncelendi
- Teklif Onayı Bekleniyor
- Onarım Onaylandı
- Onarım Devam Ediyor
- Onarım Tamamlandı

Reddedildi ve Teslim Edildi durumları kapalı talep olarak kabul edilmiştir.

## Temel İş Kuralları

- Müşteri fiyat teklifini kabul etmeden onarım başlatılamaz.
- Müşteri fiyat teklifini reddederse talep onarım yapılmadan kapatılır.
- Onarım tamamlanmadan cihaz teslim edilemez.
- Her servis talebi için en fazla bir fiyat teklifi oluşturulabilir.
- Fiyat teklifi pozitif ve sayısal olmalıdır.
- Teknisyen olarak yalnızca teknisyen rolündeki kullanıcılar atanabilir.
- Teslim işlemi servis görevlisi tarafından gerçekleştirilir.

## SQL Sorguları ve Sonuçları

### Sorgu 1

Seçilen teknisyene atanmış açık servis taleplerini listeler.

Ali Çelik isimli teknisyene ait 3 açık servis talebi elde edilmiştir.

### Sorgu 2

Müşteri kararı bekleyen fiyat tekliflerini listeler.

Müşteri kararı bekleyen 2 fiyat teklifi elde edilmiştir.

Her iki sorgu da başarıyla çalıştırılmıştır.

## Statik Test ve İnceleme

Dört statik test yöntemi incelenmiştir:

- Informal Review
- Walkthrough
- Technical Review
- Inspection

Projenin bireysel olarak hazırlanması nedeniyle Informal Review yöntemi uygulanmıştır.

İnceleme sırasında müşteri onayı olmadan onarım başlatılması ve kullanıcı rollerinin kontrol edilmesiyle ilgili eksikler belirlenmiştir.

Bu eksikler SQL trigger kodları kullanılarak giderilmiştir. Güncelleme işlemlerindeki kontroller de güçlendirilmiştir.

Ayrıntılı bulgular Statik_Test_Raporu.md dosyasında bulunmaktadır.

## Veritabanı Doğrulama Sonuçları

| Test | Sonuç |
| --- | --- |
| Müşteri onayı olmadan onarım başlatma | PASS |
| Onarım tamamlanmadan teslim yapma | PASS |
| Yanlış kullanıcı rolüyle teknisyen atama | PASS |
| Negatif fiyat teklifi oluşturma | PASS |
| Geçersiz Foreign Key kullanımı | PASS |
| Tekrarlanan Primary Key kullanımı | PASS |

Planlanan altı veritabanı kısıt testinin tamamı başarılı olmuştur.

PRAGMA integrity_check sonucunda "ok" çıktısı alınmıştır. PRAGMA foreign_key_check sonucunda yabancı anahtar ihlali bulunmamıştır.

Uygulama seviyesindeki tüm yetkilendirme, durum geçişleri ve performans gereksinimleri henüz doğrulanmamıştır.

## LLM Kullanımı ve Doğrulama

Projenin gereksinim analizi, Jira görevlerinin hazırlanması, diyagramlar, SQL kodları ve statik inceleme aşamalarında ChatGPT desteğinden yararlanılmıştır.

Oluşturulan SQL kodları doğrudan doğru kabul edilmemiştir. Kodlar Visual Studio Code terminalinde SQLite kullanılarak çalıştırılmıştır.

Karşılaşılan hatalar düzeltilmiş, sorgu sonuçları kontrol edilmiş ve geçersiz işlemler denenerek veritabanı kısıtları doğrulanmıştır.

## Bireysel Katkı

Proje Yağmur Keskin tarafından bireysel olarak hazırlanmıştır.

Gereksinim analizi, Jira planlaması, diyagramların hazırlanması, veritabanı çalışmaları, statik inceleme, testlerin çalıştırılması ve teslim hazırlıkları yapay zekâ desteğiyle yürütülmüştür.

## Jira Proje Bağlantısı

[Jira Projesi](https://yagmurkeskinn.atlassian.net/jira/software/projects/TSTS/boards/35/backlog)
