
PRAGMA foreign_keys = ON;

-- 1. Kullanici tablosu
CREATE TABLE KULLANICI (
    kullanici_id INTEGER PRIMARY KEY,
    ad_soyad VARCHAR(100) NOT NULL,
    rol VARCHAR(30) NOT NULL
        CHECK (rol IN (
            'Müşteri',
            'Teknisyen',
            'Servis Görevlisi'
        ))
);

-- 2. Cihaz tablosu
CREATE TABLE CIHAZ (
    cihaz_id INTEGER PRIMARY KEY,
    musteri_id INTEGER NOT NULL,
    cihaz_bilgisi VARCHAR(200) NOT NULL,
    FOREIGN KEY (musteri_id)
        REFERENCES KULLANICI(kullanici_id)
);

-- 3. Servis talebi tablosu
CREATE TABLE SERVIS_TALEBI (
    talep_id INTEGER PRIMARY KEY,
    cihaz_id INTEGER NOT NULL,
    teknisyen_id INTEGER,
    gorevli_id INTEGER,
    ariza_aciklamasi TEXT NOT NULL,
    ariza_tespiti TEXT,
    durum VARCHAR(50) NOT NULL DEFAULT 'Açık'
        CHECK (durum IN (
            'Açık',
            'Atandı',
            'İncelendi',
            'Teklif Onayı Bekleniyor',
            'Onarım Onaylandı',
            'Onarım Devam Ediyor',
            'Onarım Tamamlandı',
            'Reddedildi',
            'Teslim Edildi'
        )),
    olusturma_zamani TIMESTAMP NOT NULL
        DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (cihaz_id)
        REFERENCES CIHAZ(cihaz_id),
    FOREIGN KEY (teknisyen_id)
        REFERENCES KULLANICI(kullanici_id),
    FOREIGN KEY (gorevli_id)
        REFERENCES KULLANICI(kullanici_id)
);

-- 4. Fiyat teklifi tablosu
CREATE TABLE FIYAT_TEKLIFI (
    teklif_id INTEGER PRIMARY KEY,
    talep_id INTEGER NOT NULL UNIQUE,
    tutar DECIMAL(10,2) NOT NULL
        CHECK (
            typeof(tutar) IN ('integer', 'real')
            AND tutar > 0
        ),
    durum VARCHAR(50) NOT NULL
        DEFAULT 'Müşteri Kararı Bekleniyor'
        CHECK (durum IN (
            'Müşteri Kararı Bekleniyor',
            'Kabul Edildi',
            'Reddedildi'
        )),
    karar_zamani TIMESTAMP,
    FOREIGN KEY (talep_id)
        REFERENCES SERVIS_TALEBI(talep_id)
);

-- 5. Onarim tablosu
CREATE TABLE ONARIM (
    onarim_id INTEGER PRIMARY KEY,
    talep_id INTEGER NOT NULL UNIQUE,
    baslangic_zamani TIMESTAMP NOT NULL,
    bitis_zamani TIMESTAMP,
    aciklama TEXT,
    CHECK (
        bitis_zamani IS NULL
        OR bitis_zamani >= baslangic_zamani
    ),
    FOREIGN KEY (talep_id)
        REFERENCES SERVIS_TALEBI(talep_id)
);

-- 6. Teslim tablosu
CREATE TABLE TESLIM (
    teslim_id INTEGER PRIMARY KEY,
    talep_id INTEGER NOT NULL UNIQUE,
    gorevli_id INTEGER NOT NULL,
    teslim_zamani TIMESTAMP NOT NULL,
    FOREIGN KEY (talep_id)
        REFERENCES SERVIS_TALEBI(talep_id),
    FOREIGN KEY (gorevli_id)
        REFERENCES KULLANICI(kullanici_id)
);

-- Teklif kabul edilmeden onarim baslatilamaz
CREATE TRIGGER onarim_onay_kontrolu
BEFORE INSERT ON ONARIM
WHEN NOT EXISTS (
    SELECT 1 FROM FIYAT_TEKLIFI
    WHERE talep_id = NEW.talep_id
    AND durum = 'Kabul Edildi'
)
BEGIN
    SELECT RAISE(ABORT,
        'Teklif kabul edilmelidir.');
END;

-- Onarim guncellenirken teklif kontrolu
CREATE TRIGGER onarim_guncelleme_kontrolu
BEFORE UPDATE ON ONARIM
WHEN NOT EXISTS (
    SELECT 1 FROM FIYAT_TEKLIFI
    WHERE talep_id = NEW.talep_id
    AND durum = 'Kabul Edildi'
)
BEGIN
    SELECT RAISE(ABORT,
        'Teklif kabul edilmelidir.');
END;

-- Onarim bitmeden cihaz teslim edilemez
CREATE TRIGGER teslim_kontrolu
BEFORE INSERT ON TESLIM
WHEN NOT EXISTS (
    SELECT 1 FROM ONARIM
    WHERE talep_id = NEW.talep_id
    AND bitis_zamani IS NOT NULL
    AND bitis_zamani <= NEW.teslim_zamani
)
BEGIN
    SELECT RAISE(ABORT,
        'Onarim tamamlanmalidir.');
END;

-- Teslim guncellenirken onarim kontrolu
CREATE TRIGGER teslim_guncelleme_kontrolu
BEFORE UPDATE ON TESLIM
WHEN NOT EXISTS (
    SELECT 1 FROM ONARIM
    WHERE talep_id = NEW.talep_id
    AND bitis_zamani IS NOT NULL
    AND bitis_zamani <= NEW.teslim_zamani
)
BEGIN
    SELECT RAISE(ABORT,
        'Onarim tamamlanmalidir.');
END;

-- Cihaz sahibi musteri olmalidir
CREATE TRIGGER musteri_rol_kontrolu
BEFORE INSERT ON CIHAZ
WHEN NOT EXISTS (
    SELECT 1 FROM KULLANICI
    WHERE kullanici_id = NEW.musteri_id
    AND rol = 'Müşteri'
)
BEGIN
    SELECT RAISE(ABORT,
        'Cihaz sahibi musteri olmalidir.');
END;

-- Cihaz sahibi degistirilirken rol kontrolu
CREATE TRIGGER musteri_guncelleme_kontrolu
BEFORE UPDATE OF musteri_id ON CIHAZ
WHEN NOT EXISTS (
    SELECT 1 FROM KULLANICI
    WHERE kullanici_id = NEW.musteri_id
    AND rol = 'Müşteri'
)
BEGIN
    SELECT RAISE(ABORT,
        'Cihaz sahibi musteri olmalidir.');
END;

-- Atanan kullanici teknisyen olmalidir
CREATE TRIGGER teknisyen_rol_kontrolu
BEFORE INSERT ON SERVIS_TALEBI
WHEN NEW.teknisyen_id IS NOT NULL
AND NOT EXISTS (
    SELECT 1 FROM KULLANICI
    WHERE kullanici_id = NEW.teknisyen_id
    AND rol = 'Teknisyen'
)
BEGIN
    SELECT RAISE(ABORT,
        'Atanan kullanici teknisyen olmalidir.');
END;

-- Teknisyen degistirilirken rol kontrolu
CREATE TRIGGER teknisyen_guncelleme_kontrolu
BEFORE UPDATE OF teknisyen_id ON SERVIS_TALEBI
WHEN NEW.teknisyen_id IS NOT NULL
AND NOT EXISTS (
    SELECT 1 FROM KULLANICI
    WHERE kullanici_id = NEW.teknisyen_id
    AND rol = 'Teknisyen'
)
BEGIN
    SELECT RAISE(ABORT,
        'Atanan kullanici teknisyen olmalidir.');
END;

-- Servis gorevlisi atama kontrolu
CREATE TRIGGER gorevli_atama_kontrolu
BEFORE INSERT ON SERVIS_TALEBI
WHEN NEW.gorevli_id IS NOT NULL
AND NOT EXISTS (
    SELECT 1 FROM KULLANICI
    WHERE kullanici_id = NEW.gorevli_id
    AND rol = 'Servis Görevlisi'
)
BEGIN
    SELECT RAISE(ABORT,
        'Gecersiz servis gorevlisi.');
END;

-- Servis gorevlisi guncelleme kontrolu
CREATE TRIGGER gorevli_atama_guncelleme
BEFORE UPDATE OF gorevli_id ON SERVIS_TALEBI
WHEN NEW.gorevli_id IS NOT NULL
AND NOT EXISTS (
    SELECT 1 FROM KULLANICI
    WHERE kullanici_id = NEW.gorevli_id
    AND rol = 'Servis Görevlisi'
)
BEGIN
    SELECT RAISE(ABORT,
        'Gecersiz servis gorevlisi.');
END;

-- Teslimi servis gorevlisi yapmalidir
CREATE TRIGGER gorevli_rol_kontrolu
BEFORE INSERT ON TESLIM
WHEN NOT EXISTS (
    SELECT 1 FROM KULLANICI
    WHERE kullanici_id = NEW.gorevli_id
    AND rol = 'Servis Görevlisi'
)
BEGIN
    SELECT RAISE(ABORT,
        'Teslimi servis gorevlisi yapmalidir.');
END;

-- Teslim gorevlisi guncelleme kontrolu
CREATE TRIGGER teslim_gorevli_guncelleme
BEFORE UPDATE OF gorevli_id ON TESLIM
WHEN NOT EXISTS (
    SELECT 1 FROM KULLANICI
    WHERE kullanici_id = NEW.gorevli_id
    AND rol = 'Servis Görevlisi'
)
BEGIN
    SELECT RAISE(ABORT,
        'Teslimi servis gorevlisi yapmalidir.');
END;

-- Onarim basladiktan sonra teklif onayi kaldirilamaz
CREATE TRIGGER teklif_onay_koruma
BEFORE UPDATE ON FIYAT_TEKLIFI
WHEN EXISTS (
    SELECT 1 FROM ONARIM
    WHERE talep_id = OLD.talep_id
)
AND (
    NEW.durum <> 'Kabul Edildi'
    OR NEW.talep_id <> OLD.talep_id
)
BEGIN
    SELECT RAISE(ABORT,
        'Onarimi baslayan teklif degistirilemez.');
END;

-- Onarimi baslayan teklif silinemez
CREATE TRIGGER teklif_silme_kontrolu
BEFORE DELETE ON FIYAT_TEKLIFI
WHEN EXISTS (
    SELECT 1 FROM ONARIM
    WHERE talep_id = OLD.talep_id
)
BEGIN
    SELECT RAISE(ABORT,
        'Onarimi baslayan teklif silinemez.');
END;

-- Teslim edilen cihazin onarim kaydi silinemez
CREATE TRIGGER onarim_silme_kontrolu
BEFORE DELETE ON ONARIM
WHEN EXISTS (
    SELECT 1 FROM TESLIM
    WHERE talep_id = OLD.talep_id
)
BEGIN
    SELECT RAISE(ABORT,
        'Teslim edilen cihazin onarimi silinemez.');
END;

-- Teslimden sonra onarim bilgileri tutarli kalmalidir
CREATE TRIGGER onarim_teslim_koruma
BEFORE UPDATE ON ONARIM
WHEN EXISTS (
    SELECT 1 FROM TESLIM
    WHERE talep_id = OLD.talep_id
    AND (
        NEW.bitis_zamani IS NULL
        OR NEW.bitis_zamani > teslim_zamani
        OR NEW.talep_id <> OLD.talep_id
    )
)
BEGIN
    SELECT RAISE(ABORT,
        'Onarim ve teslim bilgileri tutarsiz.');
END;

-- Kullanilan rollerin sonradan degistirilmesini engelle
CREATE TRIGGER kullanici_rol_guncelleme
BEFORE UPDATE OF rol ON KULLANICI
WHEN NEW.rol <> OLD.rol
AND (
    EXISTS (
        SELECT 1 FROM CIHAZ
        WHERE musteri_id = OLD.kullanici_id
    )
    OR EXISTS (
        SELECT 1 FROM SERVIS_TALEBI
        WHERE teknisyen_id = OLD.kullanici_id
        OR gorevli_id = OLD.kullanici_id
    )
    OR EXISTS (
        SELECT 1 FROM TESLIM
        WHERE gorevli_id = OLD.kullanici_id
    )
)
BEGIN
    SELECT RAISE(ABORT,
        'Islem kaydi bulunan kullanicinin rolu degistirilemez.');
END;
