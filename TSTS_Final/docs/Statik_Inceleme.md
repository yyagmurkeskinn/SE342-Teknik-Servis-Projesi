# SE342 Final – Informal Review
Yöntem: bireysel kod okuma (Informal Review), yeni modül ve değişen entegrasyon akışı çalıştırılmadan önce. Aşağıdaki satırlar final kaynak sürümüne aittir.

| ID | Kontrol | Konum | Bulgu / karar |
|---|---|---|---|
| SR-01 | 2500 TL sınırı ve bekleyen teklif koşulu | alerts.py 2–12 | Eşik dahildir (>=); hem teklif hem talep beklemeli, NULL tutar elenir. FR-09 ile uyumlu. |
| SR-02 | Yetkiye göre uyarı görünürlüğü | app.py 67–86, 187, 203 | Müşteriye yalnız kendi, teknisyene yalnız atanan kayıtlar gelir; uyarı fonksiyonu aynı listeyi kullanır. Ayrı yetkisiz uyarı sorgusu yok. |
| SR-03 | Uyarının karar sonrasında güncellenmesi | app.py 130–134, 203–207, 259–262 | Teklif ve talep durumu aynı işlemde güncellenir. Commit sonrasında render yeniden sorgular; alert tablosu veya önbellek yok. |
| SR-04 | İstemci tarafından gönderilen işlem/oturum verileri | app.py 226, 257–262 | Kod okumasında ASCII olmayan CSRF/imza verisinin compare_digest çağrısında TypeError üretebileceği belirlendi; ASCII kontrolü eklendi. Bu bir statik bulgudur, çalıştırılmış başarısız test olarak kaydedilmedi. |
| SR-05 | HTML güvenliği | app.py 154–155, 206–207 | Cihaz adı HTML escape işleminden geçiyor, ID veritabanı birincil anahtarı. Uyarıda kullanıcı metni ham HTML olarak işlenmiyor. |

Sınırlama: gerçek kullanıcı oturumu/parola yönetimi yoktur. Demo rol seçimi ile işlem ve kayıt bazlı rol kontrolleri incelenmiştir. Bu inceleme kodun tüm olası hatalardan arındırıldığını göstermez.
