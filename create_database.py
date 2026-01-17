"""
Veritabanı ve tabloları oluşturan script
Windows Authentication kullanır
"""
import pyodbc
from datetime import datetime

# SQL Server bağlantı bilgileri
SERVER = 'DESKTOP-VM8D3DS\\SQL2EXPRESS'
DATABASE = 'KaloriTakip'
DRIVER = '{ODBC Driver 17 for SQL Server}'

def get_master_connection():
    """Master veritabanına bağlan"""
    try:
        conn_str = f'DRIVER={DRIVER};SERVER={SERVER};DATABASE=master;Trusted_Connection=yes;'
        conn = pyodbc.connect(conn_str, timeout=5)
        return conn
    except Exception as e:
        print(f"Veritabanı bağlantı hatası: {e}")
        return None

def get_db_connection():
    """KaloriTakip veritabanına bağlan"""
    try:
        conn_str = f'DRIVER={DRIVER};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;'
        conn = pyodbc.connect(conn_str, timeout=5)
        return conn
    except Exception as e:
        print(f"Veritabanı bağlantı hatası: {e}")
        return None

def create_database():
    """Veritabanını oluştur"""
    conn = get_master_connection()
    if not conn:
        print("Master veritabanına bağlanılamadı!")
        return False
    
    try:
        cursor = conn.cursor()
        
        # Veritabanı var mı kontrol et
        cursor.execute(f"SELECT name FROM sys.databases WHERE name = '{DATABASE}'")
        if cursor.fetchone():
            print(f"'{DATABASE}' veritabanı zaten mevcut.")
        else:
            # Veritabanını oluştur
            cursor.execute(f"CREATE DATABASE {DATABASE}")
            conn.commit()
            print(f"'{DATABASE}' veritabanı başarıyla oluşturuldu!")
        
        conn.close()
        return True
    except Exception as e:
        print(f"Veritabanı oluşturma hatası: {e}")
        conn.close()
        return False

def create_tables():
    """Tüm tabloları oluştur"""
    conn = get_db_connection()
    if not conn:
        print("KaloriTakip veritabanına bağlanılamadı!")
        return False
    
    try:
        cursor = conn.cursor()
        
        # 1. BesinKategorileri Tablosu
        print("BesinKategorileri tablosu oluşturuluyor...")
        cursor.execute("""
            IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[BesinKategorileri]') AND type in (N'U'))
            BEGIN
                CREATE TABLE BesinKategorileri (
                    KategoriID INT PRIMARY KEY IDENTITY(1,1),
                    KategoriAdi NVARCHAR(50) NOT NULL
                );
            END
        """)
        
        # 2. Besinler Tablosu
        print("Besinler tablosu oluşturuluyor...")
        cursor.execute("""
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
                    OlusturmaTarihi DATETIME DEFAULT GETDATE(),
                    FOREIGN KEY (KategoriID) REFERENCES BesinKategorileri(KategoriID)
                );
            END
        """)
        
        # 3. Kullanicilar Tablosu
        print("Kullanicilar tablosu oluşturuluyor...")
        cursor.execute("""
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
        """)
        
        # 4. GunlukBesinKayitlari Tablosu
        print("GunlukBesinKayitlari tablosu oluşturuluyor...")
        cursor.execute("""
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
        """)
        
        # 5. FavoriBesinler Tablosu
        print("FavoriBesinler tablosu oluşturuluyor...")
        cursor.execute("""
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
        """)
        
        # 6. GunlukKaloriKayitlari Tablosu
        print("GunlukKaloriKayitlari tablosu oluşturuluyor...")
        cursor.execute("""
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
        """)
        
        # 7. GunlukHedefler Tablosu
        print("GunlukHedefler tablosu oluşturuluyor...")
        cursor.execute("""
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
        """)
        
        # 8. AktiviteKategorileri Tablosu
        print("AktiviteKategorileri tablosu oluşturuluyor...")
        cursor.execute("""
            IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[AktiviteKategorileri]') AND type in (N'U'))
            BEGIN
                CREATE TABLE AktiviteKategorileri (
                    KategoriID INT PRIMARY KEY IDENTITY(1,1),
                    KategoriAdi NVARCHAR(50) NOT NULL
                );
            END
        """)
        
        # 9. Aktiviteler Tablosu
        print("Aktiviteler tablosu oluşturuluyor...")
        cursor.execute("""
            IF NOT EXISTS (SELECT * FROM sys.objects WHERE object_id = OBJECT_ID(N'[dbo].[Aktiviteler]') AND type in (N'U'))
            BEGIN
                CREATE TABLE Aktiviteler (
                    AktiviteID INT PRIMARY KEY IDENTITY(1,1),
                    AktiviteAdi NVARCHAR(100) NOT NULL,
                    KaloriDakika DECIMAL(8,2) NOT NULL,
                    KategoriID INT,
                    FOREIGN KEY (KategoriID) REFERENCES AktiviteKategorileri(KategoriID)
                );
            END
        """)
        
        # 10. AktiviteKayitlari Tablosu
        print("AktiviteKayitlari tablosu oluşturuluyor...")
        cursor.execute("""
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
        """)
        
        # 11. Loglar Tablosu (Zorunlu)
        print("Loglar tablosu oluşturuluyor...")
        cursor.execute("""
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
        """)
        
        # 12. KullaniciIstatistikleri Tablosu
        print("KullaniciIstatistikleri tablosu oluşturuluyor...")
        cursor.execute("""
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
        """)
        
        # İndeksler oluştur
        print("İndeksler oluşturuluyor...")
        try:
            cursor.execute("""
                IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_GunlukBesinKayitlari_KullaniciID_Tarih')
                CREATE NONCLUSTERED INDEX IX_GunlukBesinKayitlari_KullaniciID_Tarih 
                ON GunlukBesinKayitlari(KullaniciID, Tarih);
            """)
        except:
            pass
        
        try:
            cursor.execute("""
                IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_GunlukKaloriKayitlari_KullaniciID_Tarih')
                CREATE NONCLUSTERED INDEX IX_GunlukKaloriKayitlari_KullaniciID_Tarih 
                ON GunlukKaloriKayitlari(KullaniciID, Tarih);
            """)
        except:
            pass
        
        try:
            cursor.execute("""
                IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_AktiviteKayitlari_KullaniciID_Tarih')
                CREATE NONCLUSTERED INDEX IX_AktiviteKayitlari_KullaniciID_Tarih 
                ON AktiviteKayitlari(KullaniciID, Tarih);
            """)
        except:
            pass
        
        try:
            cursor.execute("""
                IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_Loglar_KullaniciID_Tarih')
                CREATE NONCLUSTERED INDEX IX_Loglar_KullaniciID_Tarih 
                ON Loglar(KullaniciID, Tarih);
            """)
        except:
            pass
        
        conn.commit()
        print("\n[OK] Tum tablolar basariyla olusturuldu!")
        
        # Örnek veriler ekle
        print("\nOrnek veriler ekleniyor...")
        insert_sample_data(cursor)
        conn.commit()
        
        conn.close()
        return True
    except Exception as e:
        print(f"Tablo olusturma hatasi: {e}")
        import traceback
        traceback.print_exc()
        conn.close()
        return False

def insert_sample_data(cursor):
    """Örnek veriler ekle"""
    try:
        # Besin Kategorileri
        cursor.execute("SELECT COUNT(*) FROM BesinKategorileri")
        if cursor.fetchone()[0] == 0:
            cursor.execute("""
                INSERT INTO BesinKategorileri (KategoriAdi) VALUES
                ('Meyveler'), ('Sebzeler'), ('Et ve Tavuk'), ('Süt Ürünleri'),
                ('Tahıllar'), ('Atıştırmalıklar'), ('İçecekler')
            """)
            print("  [+] Besin kategorileri eklendi")
        
        # Besinler
        cursor.execute("SELECT COUNT(*) FROM Besinler")
        if cursor.fetchone()[0] == 0:
            cursor.execute("""
                INSERT INTO Besinler (BesinAdi, Kalori100Gram, Protein, Karbonhidrat, Yag, KategoriID) VALUES
                ('Elma', 52, 0.3, 14, 0.2, 1),
                ('Muz', 89, 1.1, 23, 0.3, 1),
                ('Portakal', 47, 0.9, 12, 0.1, 1),
                ('Domates', 18, 0.9, 3.9, 0.2, 2),
                ('Salatalik', 16, 0.7, 3.6, 0.1, 2),
                ('Brokoli', 34, 2.8, 7, 0.4, 2),
                ('Tavuk Gogsu', 165, 31, 0, 3.6, 3),
                ('Kirmizi Et', 250, 26, 0, 15, 3),
                ('Sut', 61, 3.2, 4.8, 3.3, 4),
                ('Yogurt', 59, 10, 3.6, 0.4, 4),
                ('Peynir', 113, 7, 1, 9, 4),
                ('Ekmek', 265, 9, 49, 3.2, 5),
                ('Pirinc', 130, 2.7, 28, 0.3, 5),
                ('Makarna', 131, 5, 25, 1.1, 5),
                ('Yumurta', 155, 13, 1.1, 11, 3),
                ('Balik', 206, 22, 0, 12, 3),
                ('Ceviz', 654, 15, 14, 65, 6),
                ('Badem', 579, 21, 22, 50, 6),
                ('Cikolata', 546, 7.8, 45, 31, 6),
                ('Su', 0, 0, 0, 0, 7),
                ('Kahve', 2, 0.1, 0, 0, 7),
                ('Cay', 2, 0, 0.3, 0, 7)
            """)
            print("  [+] Besinler eklendi")
        
        # Aktivite Kategorileri
        cursor.execute("SELECT COUNT(*) FROM AktiviteKategorileri")
        if cursor.fetchone()[0] == 0:
            cursor.execute("""
                INSERT INTO AktiviteKategorileri (KategoriAdi) VALUES
                ('Kardiyovaskuler'), ('Guc Antrenmani'), ('Esneklik'), ('Gunluk Aktiviteler')
            """)
            print("  [+] Aktivite kategorileri eklendi")
        
        # Aktiviteler
        cursor.execute("SELECT COUNT(*) FROM Aktiviteler")
        if cursor.fetchone()[0] == 0:
            cursor.execute("""
                INSERT INTO Aktiviteler (AktiviteAdi, KaloriDakika, KategoriID) VALUES
                ('Yuruyus (Yavas)', 3.5, 1),
                ('Yuruyus (Hizli)', 5.5, 1),
                ('Kosu (Orta Tempo)', 10, 1),
                ('Kosu (Hizli)', 12.5, 1),
                ('Bisiklet (Orta)', 8, 1),
                ('Bisiklet (Hizli)', 12, 1),
                ('Yuzme', 10, 1),
                ('Agirlik Kaldirma', 6, 2),
                ('Pilates', 4, 3),
                ('Yoga', 3, 3),
                ('Merdiven Cikma', 8, 4),
                ('Temizlik', 4, 4),
                ('Bahce Isleri', 5, 4)
            """)
            print("  [+] Aktiviteler eklendi")
        
    except Exception as e:
        print(f"  [!] Ornek veri ekleme hatasi: {e}")

if __name__ == '__main__':
    print("=" * 50)
    print("Kalori Takip Veritabanı Kurulum Scripti")
    print("=" * 50)
    print()
    
    # Veritabanını oluştur
    if create_database():
        print()
        # Tabloları oluştur
        if create_tables():
            print()
            print("=" * 50)
            print("[OK] Kurulum tamamlandi!")
            print("=" * 50)
            print("\nSimdi uygulamayi calistirabilirsiniz:")
            print("  python app.py")
        else:
            print("\n[ERROR] Tablo olusturma basarisiz!")
    else:
        print("\n[ERROR] Veritabani olusturma basarisiz!")
