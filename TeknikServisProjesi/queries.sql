-- SORGU 1: Teknisyene atanmis acik servis talepleri

SELECT
    s.talep_id,
    k.ad_soyad AS teknisyen,
    c.cihaz_bilgisi,
    s.ariza_aciklamasi,
    s.durum
FROM SERVIS_TALEBI s
JOIN KULLANICI k
    ON s.teknisyen_id = k.kullanici_id
JOIN CIHAZ c
    ON s.cihaz_id = c.cihaz_id
WHERE s.teknisyen_id = 4
AND s.durum NOT IN ('Reddedildi', 'Teslim Edildi')
ORDER BY s.talep_id;


-- SORGU 2: Musteri karari bekleyen fiyat teklifleri

SELECT
    f.teklif_id,
    s.talep_id,
    k.ad_soyad AS musteri,
    c.cihaz_bilgisi,
    f.tutar,
    f.durum
FROM FIYAT_TEKLIFI f
JOIN SERVIS_TALEBI s
    ON f.talep_id = s.talep_id
JOIN CIHAZ c
    ON s.cihaz_id = c.cihaz_id
JOIN KULLANICI k
    ON c.musteri_id = k.kullanici_id
WHERE f.durum = 'Müşteri Kararı Bekleniyor'
ORDER BY f.teklif_id;