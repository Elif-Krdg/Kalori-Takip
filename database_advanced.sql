-- Kalori Takip - Gelişmiş Veritabanı Nesneleri
-- DCL, TCL, VIEW, TRIGGER, STORED PROCEDURE ve Diyet Listesi tabloları
-- SSMS veya apply_advanced_database.py ile çalıştırın

USE KaloriTakip;
GO

/* ============================================================
   1. DCL - Roller ve Yetkilendirme
   ============================================================ */

IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[Roller]') AND type = 'U')
BEGIN
    CREATE TABLE Roller (
        RolID INT PRIMARY KEY,
        RolAdi NVARCHAR(50) NOT NULL UNIQUE,
        Aciklama NVARCHAR(200)
    );
    INSERT INTO Roller (RolID, RolAdi, Aciklama) VALUES
        (1, N'Admin', N'Tüm kullanıcı ve sistem verilerine erişim'),
        (2, N'Kullanici', N'Kendi verilerine erişim');
END
GO

IF NOT EXISTS (SELECT * FROM sys.columns WHERE object_id = OBJECT_ID(N'Kullanicilar') AND name = 'RolID')
BEGIN
    ALTER TABLE Kullanicilar ADD RolID INT NOT NULL DEFAULT 2;
    ALTER TABLE Kullanicilar ADD CONSTRAINT FK_Kullanicilar_Rol
        FOREIGN KEY (RolID) REFERENCES Roller(RolID);
END
GO

UPDATE Kullanicilar SET RolID = 2 WHERE RolID IS NULL OR RolID NOT IN (SELECT RolID FROM Roller);
GO

-- Uygulama seviyesi yetki tablosu (DCL desteği)
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[Yetkiler]') AND type = 'U')
BEGIN
    CREATE TABLE Yetkiler (
        YetkiID INT PRIMARY KEY IDENTITY(1,1),
        YetkiKodu NVARCHAR(50) NOT NULL UNIQUE,
        Aciklama NVARCHAR(200)
    );
    INSERT INTO Yetkiler (YetkiKodu, Aciklama) VALUES
        (N'BESIN_YONET', N'Besin kataloğu yönetimi'),
        (N'KULLANICI_YONET', N'Tüm kullanıcıları görüntüleme'),
        (N'DIYET_YONET', N'Diyet listesi oluşturma ve düzenleme'),
        (N'GUNLUK_TAKIP', N'Günlük kalori ve aktivite takibi');
END
GO

IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[RolYetkileri]') AND type = 'U')
BEGIN
    CREATE TABLE RolYetkileri (
        RolID INT NOT NULL,
        YetkiID INT NOT NULL,
        PRIMARY KEY (RolID, YetkiID),
        FOREIGN KEY (RolID) REFERENCES Roller(RolID),
        FOREIGN KEY (YetkiID) REFERENCES Yetkiler(YetkiID)
    );
    INSERT INTO RolYetkileri (RolID, YetkiID)
    SELECT 1, YetkiID FROM Yetkiler;
    INSERT INTO RolYetkileri (RolID, YetkiID)
    SELECT 2, YetkiID FROM Yetkiler WHERE YetkiKodu IN (N'DIYET_YONET', N'GUNLUK_TAKIP');
END
GO

/* ============================================================
   2. Diyet Listesi Tabloları
   ============================================================ */

IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[DiyetListeleri]') AND type = 'U')
BEGIN
    CREATE TABLE DiyetListeleri (
        DiyetID INT PRIMARY KEY IDENTITY(1,1),
        KullaniciID INT NOT NULL,
        ListeAdi NVARCHAR(100) NOT NULL,
        Aciklama NVARCHAR(500) NULL,
        OlusturmaTarihi DATETIME NOT NULL DEFAULT GETDATE(),
        GuncellemeTarihi DATETIME NULL,
        FOREIGN KEY (KullaniciID) REFERENCES Kullanicilar(KullaniciID) ON DELETE CASCADE
    );
    CREATE NONCLUSTERED INDEX IX_DiyetListeleri_KullaniciID ON DiyetListeleri(KullaniciID);
END
GO

IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[DiyetOgunDetaylari]') AND type = 'U')
BEGIN
    CREATE TABLE DiyetOgunDetaylari (
        DetayID INT PRIMARY KEY IDENTITY(1,1),
        DiyetID INT NOT NULL,
        OgunTipi NVARCHAR(20) NOT NULL,
        BesinID INT NULL,
        BesinAdi NVARCHAR(100) NOT NULL,
        Gram DECIMAL(8,2) NOT NULL,
        Kalori DECIMAL(8,2) NOT NULL,
        SiraNo INT NOT NULL DEFAULT 0,
        FOREIGN KEY (DiyetID) REFERENCES DiyetListeleri(DiyetID) ON DELETE CASCADE,
        FOREIGN KEY (BesinID) REFERENCES Besinler(BesinID)
    );
    CREATE NONCLUSTERED INDEX IX_DiyetOgunDetaylari_DiyetID ON DiyetOgunDetaylari(DiyetID);
END
GO

/* ============================================================
   3. VIEW - Günlük Kalori Özetleri
   ============================================================ */

IF OBJECT_ID(N'dbo.vw_GunlukKaloriOzeti', N'V') IS NOT NULL
    DROP VIEW dbo.vw_GunlukKaloriOzeti;
GO

CREATE VIEW dbo.vw_GunlukKaloriOzeti
AS
SELECT
    u.KullaniciID,
    u.KullaniciAdi,
    d.Tarih,
    ISNULL(alinan.ToplamAlinanKalori, 0) AS ToplamAlinanKalori,
    ISNULL(harcanan.ToplamHarcananKalori, 0) AS ToplamHarcananKalori,
    ISNULL(alinan.ToplamAlinanKalori, 0) - ISNULL(harcanan.ToplamHarcananKalori, 0) AS NetKalori,
    ISNULL(hedef.HedefKalori, 2000) AS HedefKalori,
    ISNULL(alinan.BesinKayitSayisi, 0) AS BesinKayitSayisi
FROM Kullanicilar u
CROSS APPLY (
    SELECT DISTINCT CAST(Tarih AS DATE) AS Tarih
    FROM GunlukBesinKayitlari
    WHERE KullaniciID = u.KullaniciID
    UNION
    SELECT DISTINCT CAST(Tarih AS DATE)
    FROM AktiviteKayitlari
    WHERE KullaniciID = u.KullaniciID
    UNION
    SELECT CAST(GETDATE() AS DATE)
) d
LEFT JOIN (
    SELECT
        KullaniciID,
        CAST(Tarih AS DATE) AS Tarih,
        SUM(ToplamKalori) AS ToplamAlinanKalori,
        COUNT(*) AS BesinKayitSayisi
    FROM GunlukBesinKayitlari
    GROUP BY KullaniciID, CAST(Tarih AS DATE)
) alinan ON alinan.KullaniciID = u.KullaniciID AND alinan.Tarih = d.Tarih
LEFT JOIN (
    SELECT
        KullaniciID,
        CAST(Tarih AS DATE) AS Tarih,
        SUM(HarcananKalori) AS ToplamHarcananKalori
    FROM AktiviteKayitlari
    GROUP BY KullaniciID, CAST(Tarih AS DATE)
) harcanan ON harcanan.KullaniciID = u.KullaniciID AND harcanan.Tarih = d.Tarih
LEFT JOIN GunlukHedefler hedef ON hedef.KullaniciID = u.KullaniciID AND hedef.Tarih = d.Tarih
WHERE alinan.ToplamAlinanKalori IS NOT NULL
   OR harcanan.ToplamHarcananKalori IS NOT NULL
   OR d.Tarih = CAST(GETDATE() AS DATE);
GO

IF OBJECT_ID(N'dbo.vw_KullaniciGunlukOzet', N'V') IS NOT NULL
    DROP VIEW dbo.vw_KullaniciGunlukOzet;
GO

CREATE VIEW dbo.vw_KullaniciGunlukOzet
AS
SELECT
    KullaniciID,
    Tarih,
    ToplamAlinanKalori,
    ToplamHarcananKalori,
    NetKalori,
    HedefKalori,
    BesinKayitSayisi,
    CASE
        WHEN ToplamAlinanKalori <= HedefKalori THEN N'Hedef altında'
        WHEN ToplamAlinanKalori <= HedefKalori * 1.1 THEN N'Hedefe yakın'
        ELSE N'Hedef üstünde'
    END AS Durum
FROM dbo.vw_GunlukKaloriOzeti;
GO

/* ============================================================
   4. Fonksiyon ve STORED PROCEDURE (TCL ile)
   ============================================================ */

IF OBJECT_ID(N'dbo.fn_KaloriHesapla', N'FN') IS NOT NULL
    DROP FUNCTION dbo.fn_KaloriHesapla;
GO

CREATE FUNCTION dbo.fn_KaloriHesapla(@BesinID INT, @Gram DECIMAL(8,2))
RETURNS DECIMAL(8,2)
AS
BEGIN
    DECLARE @Kalori DECIMAL(8,2) = 0;
    SELECT @Kalori = (Kalori100Gram * @Gram) / 100.0
    FROM Besinler WHERE BesinID = @BesinID;
    RETURN ISNULL(@Kalori, 0);
END
GO

IF OBJECT_ID(N'dbo.sp_KaloriHesapla', N'P') IS NOT NULL
    DROP PROCEDURE dbo.sp_KaloriHesapla;
GO

CREATE PROCEDURE dbo.sp_KaloriHesapla
    @BesinID INT,
    @Gram DECIMAL(8,2),
    @ToplamKalori DECIMAL(8,2) OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET @ToplamKalori = dbo.fn_KaloriHesapla(@BesinID, @Gram);
END
GO

IF OBJECT_ID(N'dbo.sp_BesinEkle', N'P') IS NOT NULL
    DROP PROCEDURE dbo.sp_BesinEkle;
GO

CREATE PROCEDURE dbo.sp_BesinEkle
    @KullaniciID INT,
    @BesinID INT,
    @Gram DECIMAL(8,2),
    @KayitID INT OUTPUT,
    @ToplamKalori DECIMAL(8,2) OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET @KayitID = NULL;
    SET @ToplamKalori = 0;

    IF @Gram <= 0
    BEGIN
        RAISERROR(N'Gram değeri 0''dan büyük olmalıdır.', 16, 1);
        RETURN;
    END

    IF NOT EXISTS (SELECT 1 FROM Besinler WHERE BesinID = @BesinID)
    BEGIN
        RAISERROR(N'Besin bulunamadı.', 16, 1);
        RETURN;
    END

    BEGIN TRY
        BEGIN TRANSACTION;

        SET @ToplamKalori = dbo.fn_KaloriHesapla(@BesinID, @Gram);

        INSERT INTO GunlukBesinKayitlari (KullaniciID, BesinID, Gram, ToplamKalori, Tarih)
        VALUES (@KullaniciID, @BesinID, @Gram, @ToplamKalori, GETDATE());

        SET @KayitID = SCOPE_IDENTITY();

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END
GO

IF OBJECT_ID(N'dbo.sp_BesinKayitSil', N'P') IS NOT NULL
    DROP PROCEDURE dbo.sp_BesinKayitSil;
GO

CREATE PROCEDURE dbo.sp_BesinKayitSil
    @KayitID INT,
    @KullaniciID INT,
    @Basarili BIT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET @Basarili = 0;

    BEGIN TRY
        BEGIN TRANSACTION;

        IF NOT EXISTS (
            SELECT 1 FROM GunlukBesinKayitlari
            WHERE KayitID = @KayitID AND KullaniciID = @KullaniciID
        )
        BEGIN
            RAISERROR(N'Kayıt bulunamadı veya yetkiniz yok.', 16, 1);
            RETURN;
        END

        DELETE FROM GunlukBesinKayitlari
        WHERE KayitID = @KayitID AND KullaniciID = @KullaniciID;

        SET @Basarili = 1;
        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END
GO

IF OBJECT_ID(N'dbo.sp_DiyetListesiOlustur', N'P') IS NOT NULL
    DROP PROCEDURE dbo.sp_DiyetListesiOlustur;
GO

CREATE PROCEDURE dbo.sp_DiyetListesiOlustur
    @KullaniciID INT,
    @ListeAdi NVARCHAR(100),
    @Aciklama NVARCHAR(500) = NULL,
    @DiyetID INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;

    BEGIN TRY
        BEGIN TRANSACTION;

        INSERT INTO DiyetListeleri (KullaniciID, ListeAdi, Aciklama, OlusturmaTarihi)
        VALUES (@KullaniciID, @ListeAdi, @Aciklama, GETDATE());

        SET @DiyetID = SCOPE_IDENTITY();

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END
GO

IF OBJECT_ID(N'dbo.sp_DiyetOgunEkle', N'P') IS NOT NULL
    DROP PROCEDURE dbo.sp_DiyetOgunEkle;
GO

CREATE PROCEDURE dbo.sp_DiyetOgunEkle
    @DiyetID INT,
    @KullaniciID INT,
    @OgunTipi NVARCHAR(20),
    @BesinID INT = NULL,
    @BesinAdi NVARCHAR(100),
    @Gram DECIMAL(8,2),
    @Kalori DECIMAL(8,2) = NULL,
    @DetayID INT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET @DetayID = NULL;

    IF NOT EXISTS (
        SELECT 1 FROM DiyetListeleri
        WHERE DiyetID = @DiyetID AND KullaniciID = @KullaniciID
    )
    BEGIN
        RAISERROR(N'Diyet listesi bulunamadı.', 16, 1);
        RETURN;
    END

    IF @BesinID IS NOT NULL AND @Kalori IS NULL
        SET @Kalori = dbo.fn_KaloriHesapla(@BesinID, @Gram);

    IF @Kalori IS NULL
        SET @Kalori = 0;

    BEGIN TRY
        BEGIN TRANSACTION;

        DECLARE @Sira INT;
        SELECT @Sira = ISNULL(MAX(SiraNo), 0) + 1
        FROM DiyetOgunDetaylari WHERE DiyetID = @DiyetID AND OgunTipi = @OgunTipi;

        INSERT INTO DiyetOgunDetaylari (DiyetID, OgunTipi, BesinID, BesinAdi, Gram, Kalori, SiraNo)
        VALUES (@DiyetID, @OgunTipi, @BesinID, @BesinAdi, @Gram, @Kalori, @Sira);

        SET @DetayID = SCOPE_IDENTITY();

        UPDATE DiyetListeleri SET GuncellemeTarihi = GETDATE() WHERE DiyetID = @DiyetID;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END
GO

IF OBJECT_ID(N'dbo.sp_DiyetListesiSil', N'P') IS NOT NULL
    DROP PROCEDURE dbo.sp_DiyetListesiSil;
GO

CREATE PROCEDURE dbo.sp_DiyetListesiSil
    @DiyetID INT,
    @KullaniciID INT,
    @Basarili BIT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET @Basarili = 0;

    BEGIN TRY
        BEGIN TRANSACTION;

        DELETE FROM DiyetListeleri
        WHERE DiyetID = @DiyetID AND KullaniciID = @KullaniciID;

        IF @@ROWCOUNT > 0 SET @Basarili = 1;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END
GO

IF OBJECT_ID(N'dbo.sp_DiyetOgunDetaySil', N'P') IS NOT NULL
    DROP PROCEDURE dbo.sp_DiyetOgunDetaySil;
GO

CREATE PROCEDURE dbo.sp_DiyetOgunDetaySil
    @DetayID INT,
    @KullaniciID INT,
    @Basarili BIT OUTPUT
AS
BEGIN
    SET NOCOUNT ON;
    SET @Basarili = 0;

    BEGIN TRY
        BEGIN TRANSACTION;

        DELETE d
        FROM DiyetOgunDetaylari d
        INNER JOIN DiyetListeleri dl ON d.DiyetID = dl.DiyetID
        WHERE d.DetayID = @DetayID AND dl.KullaniciID = @KullaniciID;

        IF @@ROWCOUNT > 0 SET @Basarili = 1;

        COMMIT TRANSACTION;
    END TRY
    BEGIN CATCH
        IF @@TRANCOUNT > 0 ROLLBACK TRANSACTION;
        THROW;
    END CATCH
END
GO

/* ============================================================
   5. TRIGGER - Besin ekleme/silme sonrası otomatik işlemler
   ============================================================ */

IF OBJECT_ID(N'dbo.tr_GunlukBesinKayitlari_AfterInsert', N'TR') IS NOT NULL
    DROP TRIGGER dbo.tr_GunlukBesinKayitlari_AfterInsert;
GO

CREATE TRIGGER dbo.tr_GunlukBesinKayitlari_AfterInsert
ON dbo.GunlukBesinKayitlari
AFTER INSERT
AS
BEGIN
    SET NOCOUNT ON;

    INSERT INTO GunlukKaloriKayitlari (KullaniciID, ToplamKalori, Tarih)
    SELECT i.KullaniciID, i.ToplamKalori, i.Tarih
    FROM inserted i;

    MERGE KullaniciIstatistikleri AS hedef
    USING (
        SELECT
            i.KullaniciID,
            CAST(i.Tarih AS DATE) AS Tarih,
            SUM(i.ToplamKalori) AS EklenenKalori
        FROM inserted i
        GROUP BY i.KullaniciID, CAST(i.Tarih AS DATE)
    ) AS kaynak
    ON hedef.KullaniciID = kaynak.KullaniciID AND hedef.Tarih = kaynak.Tarih
    WHEN MATCHED THEN
        UPDATE SET
            ToplamAlinanKalori = hedef.ToplamAlinanKalori + kaynak.EklenenKalori,
            NetKalori = hedef.ToplamAlinanKalori + kaynak.EklenenKalori - hedef.ToplamHarcananKalori
    WHEN NOT MATCHED THEN
        INSERT (KullaniciID, Tarih, ToplamAlinanKalori, ToplamHarcananKalori, NetKalori)
        VALUES (kaynak.KullaniciID, kaynak.Tarih, kaynak.EklenenKalori, 0, kaynak.EklenenKalori);

    INSERT INTO Loglar (KullaniciID, AksiyonTipi, Aciklama, Tarih)
    SELECT
        i.KullaniciID,
        N'BESIN_EKLE_TRIGGER',
        N'Trigger: Besin kaydı eklendi - KayitID=' + CAST(i.KayitID AS NVARCHAR(20)),
        GETDATE()
    FROM inserted i;
END
GO

IF OBJECT_ID(N'dbo.tr_GunlukBesinKayitlari_AfterDelete', N'TR') IS NOT NULL
    DROP TRIGGER dbo.tr_GunlukBesinKayitlari_AfterDelete;
GO

CREATE TRIGGER dbo.tr_GunlukBesinKayitlari_AfterDelete
ON dbo.GunlukBesinKayitlari
AFTER DELETE
AS
BEGIN
    SET NOCOUNT ON;

    UPDATE ki
    SET
        ToplamAlinanKalori = CASE
            WHEN ki.ToplamAlinanKalori - d.ToplamKalori < 0 THEN 0
            ELSE ki.ToplamAlinanKalori - d.ToplamKalori
        END,
        NetKalori = CASE
            WHEN ki.ToplamAlinanKalori - d.ToplamKalori < 0 THEN 0
            ELSE ki.ToplamAlinanKalori - d.ToplamKalori
        END - ki.ToplamHarcananKalori
    FROM KullaniciIstatistikleri ki
    INNER JOIN (
        SELECT KullaniciID, CAST(Tarih AS DATE) AS Tarih, SUM(ToplamKalori) AS ToplamKalori
        FROM deleted
        GROUP BY KullaniciID, CAST(Tarih AS DATE)
    ) d ON ki.KullaniciID = d.KullaniciID AND ki.Tarih = d.Tarih;

    INSERT INTO Loglar (KullaniciID, AksiyonTipi, Aciklama, Tarih)
    SELECT
        d.KullaniciID,
        N'BESIN_SIL_TRIGGER',
        N'Trigger: Besin kaydı silindi',
        GETDATE()
    FROM deleted d;
END
GO

/* ============================================================
   6. DCL - Veritabanı rolleri ve GRANT (nesneler oluşturulduktan sonra)
   ============================================================ */

IF NOT EXISTS (SELECT * FROM sys.database_principals WHERE name = N'db_kalori_admin')
    CREATE ROLE db_kalori_admin;
IF NOT EXISTS (SELECT * FROM sys.database_principals WHERE name = N'db_kalori_user')
    CREATE ROLE db_kalori_user;
GO

GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.Kullanicilar TO db_kalori_admin;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.Besinler TO db_kalori_admin;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.GunlukBesinKayitlari TO db_kalori_admin;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.GunlukKaloriKayitlari TO db_kalori_admin;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.DiyetListeleri TO db_kalori_admin;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.DiyetOgunDetaylari TO db_kalori_admin;
GRANT EXECUTE ON SCHEMA::dbo TO db_kalori_admin;
GO

GRANT SELECT ON dbo.Besinler TO db_kalori_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.GunlukBesinKayitlari TO db_kalori_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.GunlukKaloriKayitlari TO db_kalori_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.DiyetListeleri TO db_kalori_user;
GRANT SELECT, INSERT, UPDATE, DELETE ON dbo.DiyetOgunDetaylari TO db_kalori_user;
GRANT SELECT ON dbo.vw_GunlukKaloriOzeti TO db_kalori_user;
GRANT SELECT ON dbo.vw_KullaniciGunlukOzet TO db_kalori_user;
GRANT EXECUTE ON dbo.sp_BesinEkle TO db_kalori_user;
GRANT EXECUTE ON dbo.sp_BesinKayitSil TO db_kalori_user;
GRANT EXECUTE ON dbo.sp_KaloriHesapla TO db_kalori_user;
GRANT EXECUTE ON dbo.sp_DiyetListesiOlustur TO db_kalori_user;
GRANT EXECUTE ON dbo.sp_DiyetOgunEkle TO db_kalori_user;
GRANT EXECUTE ON dbo.sp_DiyetListesiSil TO db_kalori_user;
GRANT EXECUTE ON dbo.sp_DiyetOgunDetaySil TO db_kalori_user;
GO

PRINT N'Gelişmiş veritabanı nesneleri başarıyla oluşturuldu.';
GO
