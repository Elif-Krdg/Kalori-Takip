-- Kalori Takip Veritabanı Şeması
-- SQL Server Management Studio'da çalıştırın

USE master;
GO

-- Veritabanı oluştur
IF NOT EXISTS (SELECT * FROM sys.databases WHERE name = 'KaloriTakip')
BEGIN
    CREATE DATABASE KaloriTakip;
END
GO

USE KaloriTakip;
GO

-- 1. Kullanicilar Tablosu
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[Kullanicilar]') AND type in (N'U'))
BEGIN
    CREATE TABLE Kullanicilar (
        KullaniciID INT PRIMARY KEY IDENTITY(1,1),
        Ad NVARCHAR(50) NOT NULL,
        Soyad NVARCHAR(50) NOT NULL,
        KullaniciAdi NVARCHAR(50) UNIQUE NOT NULL,
        Mail NVARCHAR(100) UNIQUE NOT NULL,
        Boy DECIMAL(5,2) NOT NULL,
        Kilo DECIMAL(5,2) NOT NULL,
        Cinsiyet NVARCHAR(10) NOT NULL,
        Yas INT NOT NULL,
        Sifre NVARCHAR(255) NOT NULL,
        KayitTarihi DATETIME NOT NULL DEFAULT GETDATE()
    );
END
GO

-- 2. Besinler Tablosu
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[Besinler]') AND type in (N'U'))
BEGIN
    CREATE TABLE Besinler (
        BesinID INT PRIMARY KEY IDENTITY(1,1),
        BesinAdi NVARCHAR(100) NOT NULL,
        Kalori100Gram DECIMAL(8,2) NOT NULL,
        Protein DECIMAL(8,2) DEFAULT 0,
        Karbonhidrat DECIMAL(8,2) DEFAULT 0,
        Yag DECIMAL(8,2) DEFAULT 0,
        KategoriID INT,
        OlusturmaTarihi DATETIME DEFAULT GETDATE()
    );
END
GO

-- 3. BesinKategorileri Tablosu
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[BesinKategorileri]') AND type in (N'U'))
BEGIN
    CREATE TABLE BesinKategorileri (
        KategoriID INT PRIMARY KEY IDENTITY(1,1),
        KategoriAdi NVARCHAR(50) NOT NULL
    );
END
GO

-- 4. GunlukBesinKayitlari Tablosu
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[GunlukBesinKayitlari]') AND type in (N'U'))
BEGIN
    CREATE TABLE GunlukBesinKayitlari (
        KayitID INT PRIMARY KEY IDENTITY(1,1),
        KullaniciID INT NOT NULL,
        BesinID INT NOT NULL,
        Gram DECIMAL(8,2) NOT NULL,
        ToplamKalori DECIMAL(8,2) NOT NULL,
        Tarih DATETIME NOT NULL DEFAULT GETDATE(),
        FOREIGN KEY (KullaniciID) REFERENCES Kullanicilar(KullaniciID),
        FOREIGN KEY (BesinID) REFERENCES Besinler(BesinID)
    );
END
GO

-- 5. FavoriBesinler Tablosu
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[FavoriBesinler]') AND type in (N'U'))
BEGIN
    CREATE TABLE FavoriBesinler (
        FavoriID INT PRIMARY KEY IDENTITY(1,1),
        KullaniciID INT NOT NULL,
        BesinID INT NOT NULL,
        EklenmeTarihi DATETIME NOT NULL DEFAULT GETDATE(),
        FOREIGN KEY (KullaniciID) REFERENCES Kullanicilar(KullaniciID),
        FOREIGN KEY (BesinID) REFERENCES Besinler(BesinID),
        UNIQUE(KullaniciID, BesinID)
    );
END
GO

-- 6. GunlukKaloriKayitlari Tablosu
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[GunlukKaloriKayitlari]') AND type in (N'U'))
BEGIN
    CREATE TABLE GunlukKaloriKayitlari (
        KayitID INT PRIMARY KEY IDENTITY(1,1),
        KullaniciID INT NOT NULL,
        ToplamKalori DECIMAL(8,2) NOT NULL,
        Tarih DATETIME NOT NULL DEFAULT GETDATE(),
        FOREIGN KEY (KullaniciID) REFERENCES Kullanicilar(KullaniciID)
    );
END
GO

-- 7. GunlukHedefler Tablosu
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[GunlukHedefler]') AND type in (N'U'))
BEGIN
    CREATE TABLE GunlukHedefler (
        HedefID INT PRIMARY KEY IDENTITY(1,1),
        KullaniciID INT NOT NULL,
        Tarih DATE NOT NULL,
        HedefKalori DECIMAL(8,2) NOT NULL,
        FOREIGN KEY (KullaniciID) REFERENCES Kullanicilar(KullaniciID),
        UNIQUE(KullaniciID, Tarih)
    );
END
GO

-- 8. Aktiviteler Tablosu
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[Aktiviteler]') AND type in (N'U'))
BEGIN
    CREATE TABLE Aktiviteler (
        AktiviteID INT PRIMARY KEY IDENTITY(1,1),
        AktiviteAdi NVARCHAR(100) NOT NULL,
        KaloriDakika DECIMAL(8,2) NOT NULL,
        KategoriID INT
    );
END
GO

-- 9. AktiviteKategorileri Tablosu
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[AktiviteKategorileri]') AND type in (N'U'))
BEGIN
    CREATE TABLE AktiviteKategorileri (
        KategoriID INT PRIMARY KEY IDENTITY(1,1),
        KategoriAdi NVARCHAR(50) NOT NULL
    );
END
GO

-- 10. AktiviteKayitlari Tablosu
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[AktiviteKayitlari]') AND type in (N'U'))
BEGIN
    CREATE TABLE AktiviteKayitlari (
        KayitID INT PRIMARY KEY IDENTITY(1,1),
        KullaniciID INT NOT NULL,
        AktiviteID INT NOT NULL,
        Sure DECIMAL(8,2) NOT NULL,
        HarcananKalori DECIMAL(8,2) NOT NULL,
        Tarih DATETIME NOT NULL DEFAULT GETDATE(),
        FOREIGN KEY (KullaniciID) REFERENCES Kullanicilar(KullaniciID),
        FOREIGN KEY (AktiviteID) REFERENCES Aktiviteler(AktiviteID)
    );
END
GO

-- 11. Loglar Tablosu (Zorunlu)
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[Loglar]') AND type in (N'U'))
BEGIN
    CREATE TABLE Loglar (
        LogID INT PRIMARY KEY IDENTITY(1,1),
        KullaniciID INT,
        AksiyonTipi NVARCHAR(50) NOT NULL,
        Aciklama NVARCHAR(500),
        Tarih DATETIME NOT NULL DEFAULT GETDATE(),
        FOREIGN KEY (KullaniciID) REFERENCES Kullanicilar(KullaniciID)
    );
END
GO

-- 12. KullaniciIstatistikleri Tablosu
IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[KullaniciIstatistikleri]') AND type in (N'U'))
BEGIN
    CREATE TABLE KullaniciIstatistikleri (
        IstatistikID INT PRIMARY KEY IDENTITY(1,1),
        KullaniciID INT NOT NULL,
        Tarih DATE NOT NULL,
        ToplamAlinanKalori DECIMAL(8,2) DEFAULT 0,
        ToplamHarcananKalori DECIMAL(8,2) DEFAULT 0,
        NetKalori DECIMAL(8,2) DEFAULT 0,
        FOREIGN KEY (KullaniciID) REFERENCES Kullanicilar(KullaniciID),
        UNIQUE(KullaniciID, Tarih)
    );
END
GO

-- Foreign Key Constraints
IF NOT EXISTS (SELECT * FROM sys.foreign_keys WHERE name = 'FK_Besinler_Kategori')
BEGIN
    ALTER TABLE Besinler
    ADD CONSTRAINT FK_Besinler_Kategori
    FOREIGN KEY (KategoriID) REFERENCES BesinKategorileri(KategoriID);
END
GO

IF NOT EXISTS (SELECT * FROM sys.foreign_keys WHERE name = 'FK_Aktiviteler_Kategori')
BEGIN
    ALTER TABLE Aktiviteler
    ADD CONSTRAINT FK_Aktiviteler_Kategori
    FOREIGN KEY (KategoriID) REFERENCES AktiviteKategorileri(KategoriID);
END
GO

-- Örnek Veriler Ekleme

-- Besin Kategorileri
IF NOT EXISTS (SELECT * FROM BesinKategorileri)
BEGIN
    INSERT INTO BesinKategorileri (KategoriAdi) VALUES
    ('Meyveler'),
    ('Sebzeler'),
    ('Et ve Tavuk'),
    ('Süt Ürünleri'),
    ('Tahıllar'),
    ('Atıştırmalıklar'),
    ('İçecekler');
END
GO

-- Besinler
IF NOT EXISTS (SELECT * FROM Besinler WHERE BesinAdi = 'Elma')
BEGIN
    INSERT INTO Besinler (BesinAdi, Kalori100Gram, Protein, Karbonhidrat, Yag, KategoriID) VALUES
    ('Elma', 52, 0.3, 14, 0.2, 1),
    ('Muz', 89, 1.1, 23, 0.3, 1),
    ('Portakal', 47, 0.9, 12, 0.1, 1),
    ('Domates', 18, 0.9, 3.9, 0.2, 2),
    ('Salatalık', 16, 0.7, 3.6, 0.1, 2),
    ('Brokoli', 34, 2.8, 7, 0.4, 2),
    ('Tavuk Göğsü', 165, 31, 0, 3.6, 3),
    ('Kırmızı Et', 250, 26, 0, 15, 3),
    ('Süt', 61, 3.2, 4.8, 3.3, 4),
    ('Yoğurt', 59, 10, 3.6, 0.4, 4),
    ('Peynir', 113, 7, 1, 9, 4),
    ('Ekmek', 265, 9, 49, 3.2, 5),
    ('Pirinç', 130, 2.7, 28, 0.3, 5),
    ('Makarna', 131, 5, 25, 1.1, 5),
    ('Yumurta', 155, 13, 1.1, 11, 3),
    ('Balık', 206, 22, 0, 12, 3),
    ('Ceviz', 654, 15, 14, 65, 6),
    ('Badem', 579, 21, 22, 50, 6),
    ('Çikolata', 546, 7.8, 45, 31, 6),
    ('Su', 0, 0, 0, 0, 7),
    ('Kahve', 2, 0.1, 0, 0, 7),
    ('Çay', 2, 0, 0.3, 0, 7);
END
GO

-- Aktivite Kategorileri
IF NOT EXISTS (SELECT * FROM AktiviteKategorileri)
BEGIN
    INSERT INTO AktiviteKategorileri (KategoriAdi) VALUES
    ('Kardiyovasküler'),
    ('Güç Antrenmanı'),
    ('Esneklik'),
    ('Günlük Aktiviteler');
END
GO

-- Aktiviteler
IF NOT EXISTS (SELECT * FROM Aktiviteler WHERE AktiviteAdi = 'Yürüyüş')
BEGIN
    INSERT INTO Aktiviteler (AktiviteAdi, KaloriDakika, KategoriID) VALUES
    ('Yürüyüş (Yavaş)', 3.5, 1),
    ('Yürüyüş (Hızlı)', 5.5, 1),
    ('Koşu (Orta Tempo)', 10, 1),
    ('Koşu (Hızlı)', 12.5, 1),
    ('Bisiklet (Orta)', 8, 1),
    ('Bisiklet (Hızlı)', 12, 1),
    ('Yüzme', 10, 1),
    ('Ağırlık Kaldırma', 6, 2),
    ('Pilates', 4, 3),
    ('Yoga', 3, 3),
    ('Merdiven Çıkma', 8, 4),
    ('Temizlik', 4, 4),
    ('Bahçe İşleri', 5, 4);
END
GO

-- İndeksler (Performans için)
CREATE NONCLUSTERED INDEX IX_GunlukBesinKayitlari_KullaniciID_Tarih 
ON GunlukBesinKayitlari(KullaniciID, Tarih);
GO

CREATE NONCLUSTERED INDEX IX_GunlukKaloriKayitlari_KullaniciID_Tarih 
ON GunlukKaloriKayitlari(KullaniciID, Tarih);
GO

CREATE NONCLUSTERED INDEX IX_AktiviteKayitlari_KullaniciID_Tarih 
ON AktiviteKayitlari(KullaniciID, Tarih);
GO

CREATE NONCLUSTERED INDEX IX_Loglar_KullaniciID_Tarih 
ON Loglar(KullaniciID, Tarih);
GO

PRINT 'Veritabanı başarıyla oluşturuldu!';
