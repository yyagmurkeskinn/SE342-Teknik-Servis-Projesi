PRAGMA foreign_keys = ON;

-- Kullanici bilgileri
INSERT INTO KULLANICI VALUES
(1, 'Ahmet Yılmaz', 'Müşteri'),
(2, 'Ayşe Demir', 'Müşteri'),
(3, 'Mehmet Kaya', 'Müşteri'),
(4, 'Ali Çelik', 'Teknisyen'),
(5, 'Burak Aydın', 'Teknisyen'),
(6, 'Elif Koç', 'Servis Görevlisi');

-- Cihaz bilgileri
INSERT INTO CIHAZ VALUES
(1, 1, 'Samsung Telefon'),
(2, 2, 'Lenovo Laptop'),
(3, 3, 'Apple iPhone'),
(4, 1, 'HP Laptop'),
(5, 2, 'Samsung Tablet'),
(6, 3, 'Asus Laptop');

-- Servis talepleri
INSERT INTO SERVIS_TALEBI VALUES
(1, 1, 4, 6, 'Ekran açılmıyor',
 'Ekran arızası', 'Teklif Onayı Bekleniyor',
 '2026-12-01 09:00:00'),

(2, 2, 4, 6, 'Bilgisayar açılmıyor',
 'Anakart arızası', 'Onarım Devam Ediyor',
 '2026-12-02 10:00:00'),

(3, 3, 5, 6, 'Batarya çabuk bitiyor',
 'Batarya arızası', 'Reddedildi',
 '2026-12-03 11:00:00'),

(4, 4, 4, 6, 'Klavye çalışmıyor',
 'Klavye arızası', 'Teslim Edildi',
 '2026-12-04 12:00:00'),

(5, 5, 5, 6, 'Şarj olmuyor',
 'Şarj soketi arızası', 'Teklif Onayı Bekleniyor',
 '2026-12-05 13:00:00'),

(6, 6, 4, 6, 'Cihaz çok ısınıyor',
 NULL, 'Atandı',
 '2026-12-06 14:00:00');

-- Fiyat teklifleri
INSERT INTO FIYAT_TEKLIFI VALUES
(1, 1, 2500, 'Müşteri Kararı Bekleniyor', NULL),
(2, 2, 4000, 'Kabul Edildi', '2026-12-03 10:00:00'),
(3, 3, 1800, 'Reddedildi', '2026-12-04 11:00:00'),
(4, 4, 1200, 'Kabul Edildi', '2026-12-05 09:00:00'),
(5, 5, 900, 'Müşteri Kararı Bekleniyor', NULL);

-- Onarim bilgileri
INSERT INTO ONARIM VALUES
(1, 2, '2026-12-03 12:00:00', NULL, NULL),

(2, 4, '2026-12-05 10:00:00',
 '2026-12-06 11:00:00', 'Klavye değiştirildi');

-- Teslim bilgileri
INSERT INTO TESLIM VALUES
(1, 4, 6, '2026-12-07 14:00:00');