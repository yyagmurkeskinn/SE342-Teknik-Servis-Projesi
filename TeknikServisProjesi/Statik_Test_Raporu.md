# SE342 -- Statik Test ve İnceleme Raporu

**Proje:** Teknik Servis ve Tamir Takip Sistemi\
**Öğrenci:** Yağmur Keskin\
**Öğrenci numarası:** 230706027\
**Tarih:** 09.12.2026\
**Jira görevleri:** TSTS-25, TSTS-26, TSTS-27

## 1. Amaç

Bu çalışmada gereksinimleri ve SQL tasarımını uygulama geliştirilmeden
önce inceleyerek eksik kontrolleri belirlemeyi amaçladım. Özellikle
müşteri onayı olmadan onarım başlatılmaması ve kullanıcı rollerinin
doğru kullanılması üzerinde durdum.

## 2. Statik test yöntemleri

 | Yöntem | İncelenecek belge | Kim tarafından? | Nasıl uygulanır? |
|---|---|---|---|
| Informal Review | Gereksinim belgesi ve schema.sql | Projeyi hazırlayan öğrenci | Gereksinimler ve SQL kısıtları karşılaştırılarak eksiklikler belirlenir. |
| Walkthrough | Sequence diyagramı | Diyagramı hazırlayan öğrenci | Müşterinin kabul ve ret senaryoları adım adım incelenir. |
| Technical Review | ERD ve SQL dosyaları | Teknik bilgiye sahip inceleyici | Tablo ilişkileri, anahtarlar ve veri bütünlüğü kısıtları değerlendirilir. |
| Inspection | Gereksinim belgesi ve UML diyagramları | Moderatör, yazar, inceleyici ve kayıtçı | Kontrol listesi kullanılarak sistematik inceleme yapılır ve bulgular kaydedilir. |
    
  -----------------------------------------------------------------------

## 3. Uygulanan yöntem: Informal Review

Projeyi bireysel hazırladığım için Informal Review yöntemini seçtim.
Gereksinimlerle schema.sql dosyasındaki tablo ve kısıtları
karşılaştırdım. İncelemede kodu çalıştırmadan iş kurallarının SQL
tasarımında nasıl karşılandığına baktım. Daha sonra yaptığım
düzeltmeleri ayrı SQL kontrolleriyle doğruladım.

## 4. İnceleme bulguları

### Bulgu 1 -- Müşteri onayı olmadan onarım başlatılması riski

-   **Konum:** FR-06, schema.sql, ONARIM tablosu ve FIYAT_TEKLIFI
    ilişkisi.
-   **Sorun:** Yalnızca yabancı anahtar kullanılması, ilgili fiyat
    teklifinin müşteri tarafından kabul edildiğini garanti etmez. İlk
    trigger kontrolü de yalnızca INSERT işlemini kapsıyordu.
-   **Etkisi:** Onay alınmadan onarım kaydı oluşturulması veya
    güncelleme yoluyla onaysız talebe bağlanması riski oluşur.
-   **Düzeltme:** INSERT ve UPDATE işlemlerinde kabul edilmiş teklif
    arayan trigger kontrolleri eklendi. Onarımı bulunan teklifin
    onayının kaldırılması ve teklifin silinmesi de engellendi.
-   **Doğrulama:** Onay bekleyen 1 numaralı talep için onarım ekleme
    denemesi `Teklif kabul edilmelidir.` hatasıyla engellendi. Yeni
    UPDATE ve DELETE kontrolleri bu testte ayrıca denenmedi.

### Bulgu 2 -- Yanlış kullanıcı rolüyle teknisyen atanması riski

-   **Konum:** FR-02, schema.sql, SERVIS_TALEBI.teknisyen_id alanı.
-   **Sorun:** Yabancı anahtar kullanıcının varlığını kontrol eder ancak
    rolünün teknisyen olduğunu tek başına doğrulamaz.
-   **Etkisi:** Müşteri veya servis görevlisi yanlışlıkla teknisyen
    olarak atanabilir.
-   **Düzeltme:** Teknisyen atamasında INSERT ve UPDATE işlemleri için
    rol kontrolü yapan trigger'lar kullanıldı.
-   **Doğrulama:** 6 numaralı talebe müşteri rolündeki 1 numaralı
    kullanıcı atanmak istendiğinde
    `Atanan kullanici teknisyen olmalidir.` hatası alındı.

## 5. Düzeltme sonrası SQL doğrulaması

Aşağıdaki kontroller statik incelemenin kendisi değil, inceleme
sonrasında veritabanında yapılan çalıştırma kontrolleridir.
`teknik_servis_son_kontrol.db` adlı yeni veritabanında schema.sql,
seed.sql ve queries.sql sırasıyla çalıştırıldı.

  -----------------------------------------------------------------------
  Kontrol                 Gözlenen sonuç          Durum
  ----------------------- ----------------------- -----------------------
  Onaysız onarım ekleme   Teklif kabul            PASS
                          edilmelidir.            

  Onarım bitmeden teslim  Onarim tamamlanmalidir. PASS

  Müşteriyi teknisyen     Atanan kullanici        PASS
  olarak atama            teknisyen olmalidir.    

  Negatif fiyat           CHECK constraint failed PASS

  Geçersiz cihaz kimliği  FOREIGN KEY constraint  PASS
                          failed                  

  Tekrarlanan kullanıcı   UNIQUE constraint       PASS
  kimliği                 failed                  

  integrity_check         ok                      PASS

  foreign_key_check       İhlal çıktısı yok       PASS
  -----------------------------------------------------------------------

İki SQL sorgusu da beklenen sonuçları verdi: Ali Çelik'e atanmış üç açık
servis talebi ve müşteri kararı bekleyen iki fiyat teklifi. Negatif
testlerde hata alınması beklenen sonuçtur.

## 6. LLM kullanımı ve doğrulama

ChatGPT'den gereksinimlerin düzenlenmesi, Jira görevlerinin
hazırlanması, diyagram taslakları, SQL kodu ve inceleme bulgularının
değerlendirilmesi için destek aldım. Üretilen SQL kodunu doğrudan doğru
kabul etmek yerine kendi bilgisayarımda SQLite ile çalıştırdım. İlk
kopyalama veya dosya içeriği sorunu nedeniyle SQL çalıştırma hatası
aldım. Tam schema.sql kodunu yeniden kaydettikten sonra temiz bir
veritabanında üç SQL dosyasını çalıştırdım ve sonuçları kontrol ettim.
Geçersiz işlemleri deneyerek altı kısıtın beklenen hataları verdiğini
doğruladım.

## 7. Sonuç ve sınırlamalar

Statik inceleme sonucunda belirlenen iki temel risk için SQL kontrolleri
güçlendirildi. Yapılan altı kısıt testi başarılı oldu ve veritabanı
bütünlük kontrolünde hata bulunmadı. Ancak tüm durum geçişleri, tüm yeni
trigger'lar, uygulama seviyesindeki yetkilendirme ve performans
gereksinimleri doğrulanmadı. Bu nedenle sonuçlar yalnızca
gerçekleştirilen kontroller için geçerlidir. Web veya mobil uygulama
testleri bu çalışmanın kapsamında değildir.
