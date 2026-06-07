# 🍎 Kalori Takip Uygulaması

Python Flask tabanlı web uygulaması ile günlük kalori takibi yapabileceğiniz profesyonel bir sistem.

## 📋 Özellikler

- ✅ Kullanıcı kayıt ve giriş sistemi
- ✅ Günlük kalori hedefi belirleme
- ✅ Besin ekleme ve takibi
- ✅ Favori besinler listesi
- ✅ Aktivite takibi ve kalori harcama hesaplama
- ✅ Haftalık kalori ve aktivite grafikleri
- ✅ Profil bilgileri güncelleme
- ✅ Modern ve kullanıcı dostu arayüz
- ✅ Kişisel diyet listesi oluşturabilme

## 🛠️ Teknolojiler

- **Backend:** Python Flask
- **Frontend:** HTML, CSS, JavaScript
- **Veritabanı:** SQL Server Management Studio
- **Grafikler:** Chart.js

## 📦 Kurulum

### 1. Gereksinimler

- Python 3.7+
- SQL Server Management Studio
- ODBC Driver 17 for SQL Server

### 2. Python Paketlerini Yükleyin

```bash
pip install -r requirements.txt
```

### 3. Veritabanı Kurulumu

1. SQL Server Management Studio'yu açın
2. `database_setup.sql` dosyasını açın ve çalıştırın
3. Bu işlem veritabanını ve tüm tabloları oluşturacaktır

### 4. Veritabanı Bağlantı Ayarları

`app.py` dosyasındaki veritabanı bağlantı bilgilerini düzenleyin:

```python
SERVER = 'localhost'  # SQL Server adresiniz
DATABASE = 'KaloriTakip'
USERNAME = 'sa'  # Kullanıcı adınız
PASSWORD = 'your_password'  # Şifreniz
DRIVER = '{ODBC Driver 17 for SQL Server}'
```

### 5. Uygulamayı Çalıştırın

```bash
python app.py
```

Uygulama `http://localhost:5000` adresinde çalışacaktır.

## 📊 Veritabanı Yapısı

Proje 12 tablo içermektedir:

1. **Kullanicilar** - Kullanıcı bilgileri
2. **Besinler** - Besin veritabanı
3. **BesinKategorileri** - Besin kategorileri
4. **GunlukBesinKayitlari** - Günlük besin kayıtları
5. **FavoriBesinler** - Kullanıcı favori besinleri
6. **GunlukKaloriKayitlari** - Günlük kalori kayıtları
7. **GunlukHedefler** - Günlük kalori hedefleri
8. **Aktiviteler** - Aktivite veritabanı
9. **AktiviteKategorileri** - Aktivite kategorileri
10. **AktiviteKayitlari** - Aktivite kayıtları
11. **Loglar** - Sistem logları (zorunlu)
12. **KullaniciIstatistikleri** - Kullanıcı istatistikleri

## 🎨 Sayfalar

- **Giriş Sayfası** (`/login`) - Kullanıcı girişi
- **Kayıt Sayfası** (`/register`) - Yeni kullanıcı kaydı
- **Ana Sayfa** (`/ana_sayfa`) - Günlük hedef ve haftalık grafik
- **Besinler** (`/besinler`) - Besin ekleme ve takibi
- **Günlük Takip** (`/gunluk_takip`) - Kalori ve aktivite takibi
- **Profil** (`/profil`) - Profil bilgileri güncelleme
- **Diyet Listem** (`/diyet_listesi`) - Diyet oluşturabilme

## 🔐 Güvenlik

- Şifreler bcrypt ile hash'lenmiştir
- Session yönetimi ile kullanıcı oturum kontrolü
- SQL injection koruması (parametreli sorgular)

## 📝 Notlar

- Veritabanı bağlantı bilgilerinizi güvenli tutun
- Production ortamında `app.secret_key` değerini değiştirin
- Debug modunu production'da kapatın

## 🐛 Sorun Giderme

### Veritabanı Bağlantı Hatası

- SQL Server'ın çalıştığından emin olun
- ODBC Driver 17 for SQL Server'ın yüklü olduğunu kontrol edin
- Bağlantı bilgilerinin doğru olduğundan emin olun

### Port Hatası

Eğer 5000 portu kullanılıyorsa, `app.py` dosyasının sonundaki port numarasını değiştirin:

```python
app.run(debug=True, port=5001)
```

## 📄 Lisans

Bu proje eğitim amaçlıdır.