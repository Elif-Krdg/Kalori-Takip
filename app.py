from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_bcrypt import Bcrypt
from functools import wraps
import pyodbc
from datetime import datetime, timedelta
import json

app = Flask(__name__)
app.secret_key = 'kalori_takip_secret_key_2024'
bcrypt = Bcrypt(app)

# SQL Server bağlantı bilgileri
SERVER = 'DESKTOP-VM8D3DS\\SQL2EXPRESS'  # Backslash'i escape et
DATABASE = 'KaloriTakip'
DRIVER = '{ODBC Driver 17 for SQL Server}'
USE_WINDOWS_AUTH = True  # Windows Authentication kullanıyoruz

def get_db_connection():
    """Veritabanı bağlantısı oluştur"""
    try:
        if USE_WINDOWS_AUTH:
            # Windows Authentication kullan
            conn_str = f'DRIVER={DRIVER};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;'
        else:
            # SQL Server Authentication kullan (şifre varsa)
            USERNAME = 'sa'
            PASSWORD = 'your_password'
            conn_str = f'DRIVER={DRIVER};SERVER={SERVER};DATABASE={DATABASE};UID={USERNAME};PWD={PASSWORD}'
        
        conn = pyodbc.connect(conn_str, timeout=5)
        return conn
    except Exception as e:
        print(f"Veritabanı bağlantı hatası: {e}")
        import traceback
        traceback.print_exc()
        return None


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        if session.get('rol_adi') != 'Admin':
            return render_template('error.html', error='Bu sayfaya erişim yetkiniz yok.')
        return f(*args, **kwargs)
    return decorated


def kullanici_yetkisi_var(yetki_kodu):
    """RolYetkileri tablosundan yetki kontrolü (DCL uygulama katmanı)."""
    conn = get_db_connection()
    if not conn:
        return False
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 1 FROM RolYetkileri ry
            INNER JOIN Yetkiler y ON ry.YetkiID = y.YetkiID
            WHERE ry.RolID = ? AND y.YetkiKodu = ?
        """, (session.get('rol_id', 2), yetki_kodu))
        ok = cursor.fetchone() is not None
        conn.close()
        return ok
    except Exception:
        if conn:
            conn.close()
        return yetki_kodu in ('DIYET_YONET', 'GUNLUK_TAKIP')


def _sp_besin_ekle(conn, kullanici_id, besin_id, gram):
    """Stored procedure ile besin ekle (TCL + trigger destekli)."""
    cursor = conn.cursor()
    kayit_id = cursor.execute("""
        DECLARE @KayitID INT, @ToplamKalori DECIMAL(8,2);
        EXEC dbo.sp_BesinEkle @KullaniciID=?, @BesinID=?, @Gram=?,
            @KayitID=@KayitID OUTPUT, @ToplamKalori=@ToplamKalori OUTPUT;
        SELECT @KayitID, @ToplamKalori;
    """, (kullanici_id, besin_id, gram)).fetchone()
    return float(kayit_id[1]) if kayit_id else 0


def _sp_besin_kayit_sil(conn, kayit_id, kullanici_id):
    cursor = conn.cursor()
    row = cursor.execute("""
        DECLARE @Basarili BIT;
        EXEC dbo.sp_BesinKayitSil @KayitID=?, @KullaniciID=?, @Basarili=@Basarili OUTPUT;
        SELECT @Basarili;
    """, (kayit_id, kullanici_id)).fetchone()
    return bool(row and row[0])


@app.route('/')
def index():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    return redirect(url_for('ana_sayfa'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        kullanici_adi = request.form.get('kullanici_adi')
        sifre = request.form.get('sifre')
        
        if not kullanici_adi or not sifre:
            return render_template('login.html', error='Lütfen kullanıcı adı ve şifre girin!')
        
        conn = get_db_connection()
        if not conn:
            return render_template('login.html', error='Veritabanı bağlantı hatası! Lütfen veritabanı ayarlarını kontrol edin.')
        
        try:
            cursor = conn.cursor()
            cursor.execute("""
                SELECT k.KullaniciID, k.Sifre, k.Ad, k.Soyad,
                       ISNULL(k.RolID, 2), ISNULL(r.RolAdi, N'Kullanici')
                FROM Kullanicilar k
                LEFT JOIN Roller r ON k.RolID = r.RolID
                WHERE k.KullaniciAdi = ?
            """, (kullanici_adi,))
            user = cursor.fetchone()
            conn.close()
            
            if user:
                if bcrypt.check_password_hash(user[1], sifre):
                    session['user_id'] = user[0]
                    session['kullanici_adi'] = kullanici_adi
                    session['ad'] = user[2] if user[2] else ''
                    session['soyad'] = user[3] if user[3] else ''
                    session['rol_id'] = int(user[4]) if user[4] else 2
                    session['rol_adi'] = user[5] if user[5] else 'Kullanici'
                    return redirect(url_for('ana_sayfa'))
                else:
                    return render_template('login.html', error='Kullanıcı adı veya şifre hatalı!')
            else:
                return render_template('login.html', error='Kullanıcı adı veya şifre hatalı!')
        except Exception as e:
            conn.close()
            print(f"Giriş hatası: {e}")
            return render_template('login.html', error=f'Bir hata oluştu: {str(e)}')
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        try:
            # Form verilerini al ve validasyon yap
            ad = request.form.get('ad', '').strip()
            soyad = request.form.get('soyad', '').strip()
            kullanici_adi = request.form.get('kullanici_adi', '').strip()
            mail = request.form.get('mail', '').strip()
            boy_str = request.form.get('boy', '').strip()
            kilo_str = request.form.get('kilo', '').strip()
            cinsiyet = request.form.get('cinsiyet', '').strip()
            yas_str = request.form.get('yas', '').strip()
            sifre = request.form.get('sifre', '')
            sifre_tekrar = request.form.get('sifre_tekrar', '')
            
            # Validasyon kontrolleri
            if not all([ad, soyad, kullanici_adi, mail, boy_str, kilo_str, cinsiyet, yas_str, sifre]):
                return render_template('register.html', error='Lütfen tüm alanları doldurun!')
            
            if sifre != sifre_tekrar:
                return render_template('register.html', error='Şifreler eşleşmiyor!')
            
            if len(sifre) < 6:
                return render_template('register.html', error='Şifre en az 6 karakter olmalıdır!')
            
            try:
                boy = float(boy_str)
                kilo = float(kilo_str)
                yas = int(yas_str)
            except ValueError:
                return render_template('register.html', error='Boy, kilo ve yaş sayısal değer olmalıdır!')
            
            if boy <= 0 or boy > 300:
                return render_template('register.html', error='Boy değeri 0-300 cm arasında olmalıdır!')
            
            if kilo <= 0 or kilo > 500:
                return render_template('register.html', error='Kilo değeri 0-500 kg arasında olmalıdır!')
            
            if yas <= 0 or yas > 150:
                return render_template('register.html', error='Yaş değeri 0-150 arasında olmalıdır!')
            
            if cinsiyet not in ['Erkek', 'Kadın']:
                return render_template('register.html', error='Geçerli bir cinsiyet seçiniz!')
            
            # Mail format kontrolü (basit)
            if '@' not in mail or '.' not in mail:
                return render_template('register.html', error='Geçerli bir e-posta adresi giriniz!')
            
            hashed_password = bcrypt.generate_password_hash(sifre).decode('utf-8')
            
            conn = get_db_connection()
            if not conn:
                return render_template('register.html', error='Veritabanı bağlantı hatası! Lütfen daha sonra tekrar deneyin.')
            
            try:
                cursor = conn.cursor()
                
                # Kullanıcı adı kontrolü
                cursor.execute("SELECT KullaniciID FROM Kullanicilar WHERE KullaniciAdi = ?", (kullanici_adi,))
                if cursor.fetchone():
                    conn.close()
                    return render_template('register.html', error='Bu kullanıcı adı zaten kullanılıyor!')
                
                # Mail kontrolü
                cursor.execute("SELECT KullaniciID FROM Kullanicilar WHERE Mail = ?", (mail,))
                if cursor.fetchone():
                    conn.close()
                    return render_template('register.html', error='Bu e-posta adresi zaten kayıtlı!')
                
                # Kullanıcı ekle - OUTPUT INSERTED kullanarak ID'yi al
                cursor.execute("""
                    INSERT INTO Kullanicilar (Ad, Soyad, KullaniciAdi, Mail, Boy, Kilo, Cinsiyet, Yas, Sifre, KayitTarihi, RolID)
                    OUTPUT INSERTED.KullaniciID
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 2)
                """, (ad, soyad, kullanici_adi, mail, boy, kilo, cinsiyet, yas, hashed_password, datetime.now()))
                
                result = cursor.fetchone()
                if not result:
                    conn.rollback()
                    conn.close()
                    return render_template('register.html', error='Kullanıcı kaydı oluşturulamadı!')
                
                user_id = result[0]
                conn.commit()
                conn.close()
                
                # Log kaydı
                try:
                    log_action('KULLANICI_KAYIT', user_id, f'Yeni kullanıcı kaydı: {kullanici_adi}')
                except:
                    pass  # Log hatası kayıt işlemini engellemesin
                
                return redirect(url_for('login'))
                
            except pyodbc.IntegrityError as e:
                conn.rollback()
                conn.close()
                error_msg = str(e)
                if 'KullaniciAdi' in error_msg:
                    return render_template('register.html', error='Bu kullanıcı adı zaten kullanılıyor!')
                elif 'Mail' in error_msg:
                    return render_template('register.html', error='Bu e-posta adresi zaten kayıtlı!')
                else:
                    return render_template('register.html', error='Kayıt hatası: Veritabanı kısıtlaması ihlali!')
            except Exception as e:
                if conn:
                    conn.rollback()
                    conn.close()
                print(f"Kayıt hatası: {e}")
                import traceback
                traceback.print_exc()
                return render_template('register.html', error=f'Kayıt hatası: {str(e)}')
        except Exception as e:
            print(f"Genel kayıt hatası: {e}")
            import traceback
            traceback.print_exc()
            return render_template('register.html', error=f'Bir hata oluştu: {str(e)}')
    
    return render_template('register.html')

@app.route('/ana_sayfa')
def ana_sayfa():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = None
    cursor = None
    
    try:
        conn = get_db_connection()
        if not conn:
            return render_template('error.html', error='Veritabanı bağlantı hatası! Lütfen veritabanı ayarlarını kontrol edin.')
        
        cursor = conn.cursor()
        
        # Günlük kalori hedefi
        hedef_kalori = 2000
        try:
            cursor.execute("SELECT HedefKalori FROM GunlukHedefler WHERE KullaniciID = ? AND Tarih = ?", 
                          (user_id, datetime.now().date()))
            hedef = cursor.fetchone()
            if hedef:
                hedef_kalori = float(hedef[0])
        except Exception as e:
            print(f"Hedef kalori hatası: {e}")
            hedef_kalori = 2000
        
        # Son 7 günün kalori verileri (VIEW üzerinden)
        kalori_verileri = []
        try:
            cursor.execute("""
                SELECT Tarih, ToplamAlinanKalori
                FROM dbo.vw_GunlukKaloriOzeti
                WHERE KullaniciID = ? AND Tarih >= DATEADD(day, -7, CAST(GETDATE() AS DATE))
                ORDER BY Tarih
            """, (user_id,))
            
            for row in cursor.fetchall():
                kalori_verileri.append({
                    'tarih': row[0].strftime('%Y-%m-%d') if hasattr(row[0], 'strftime') else str(row[0]),
                    'kalori': float(row[1]) if row[1] else 0
                })
        except Exception as e:
            print(f"Kalori verileri hatası (VIEW): {e}")
            cursor.execute("""
                SELECT CAST(Tarih AS DATE) as Tarih, SUM(ToplamKalori) as ToplamKalori
                FROM GunlukKaloriKayitlari
                WHERE KullaniciID = ? AND Tarih >= DATEADD(day, -7, GETDATE())
                GROUP BY CAST(Tarih AS DATE)
                ORDER BY Tarih
            """, (user_id,))
            for row in cursor.fetchall():
                kalori_verileri.append({
                    'tarih': row[0].strftime('%Y-%m-%d'),
                    'kalori': float(row[1]) if row[1] else 0
                })
        
        # Verileri topladık, şimdi bağlantıyı kapat
        if cursor:
            cursor.close()
        if conn:
            conn.close()
        
        # Template'i render et (bağlantı kapalıyken)
        return render_template('ana_sayfa.html', hedef_kalori=hedef_kalori, kalori_verileri=json.dumps(kalori_verileri))
        
    except Exception as e:
        # Hata durumunda bağlantıları kapat
        if cursor:
            try:
                cursor.close()
            except:
                pass
        if conn:
            try:
                conn.close()
            except:
                pass
        print(f"Ana sayfa hatası: {e}")
        import traceback
        traceback.print_exc()
        return render_template('error.html', error=f'Bir hata oluştu: {str(e)}')

@app.route('/besinler')
def besinler():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = None
    cursor = None
    
    try:
        conn = get_db_connection()
        if not conn:
            return render_template('error.html', error='Veritabanı bağlantı hatası!')
        
        cursor = conn.cursor()
        
        # Bugün yediklerim
        cursor.execute("""
            SELECT b.BesinAdi, gbk.Gram, gbk.ToplamKalori, gbk.KayitID
            FROM GunlukBesinKayitlari gbk
            INNER JOIN Besinler b ON gbk.BesinID = b.BesinID
            WHERE gbk.KullaniciID = ? AND CAST(gbk.Tarih AS DATE) = CAST(GETDATE() AS DATE)
            ORDER BY gbk.Tarih DESC
        """, (user_id,))
        
        bugun_yediklerim = []
        toplam_kalori = 0
        for row in cursor.fetchall():
            bugun_yediklerim.append({
                'besin_adi': row[0],
                'gram': float(row[1]),
                'kalori': float(row[2]),
                'kayit_id': row[3]
            })
            toplam_kalori += float(row[2])
        
        # Favori besinler
        cursor.execute("""
            SELECT f.FavoriID, b.BesinAdi, b.Kalori100Gram
            FROM FavoriBesinler f
            INNER JOIN Besinler b ON f.BesinID = b.BesinID
            WHERE f.KullaniciID = ?
            ORDER BY b.BesinAdi
        """, (user_id,))
        
        favori_besinler = []
        for row in cursor.fetchall():
            favori_besinler.append({
                'favori_id': row[0],
                'besin_adi': row[1],
                'kalori_100gram': float(row[2])
            })
        
        # Verileri topladık, şimdi bağlantıyı kapat
        if cursor:
            cursor.close()
        if conn:
            conn.close()
        
        # Template'i render et (bağlantı kapalıyken)
        return render_template('besinler.html', 
                             bugun_yediklerim=bugun_yediklerim,
                             toplam_kalori=toplam_kalori,
                             favori_besinler=favori_besinler)
    except Exception as e:
        # Hata durumunda bağlantıları kapat
        if cursor:
            try:
                cursor.close()
            except:
                pass
        if conn:
            try:
                conn.close()
            except:
                pass
        print(f"Besinler sayfası hatası: {e}")
        import traceback
        traceback.print_exc()
        return render_template('error.html', error=f'Bir hata oluştu: {str(e)}')

@app.route('/api/besin_ara', methods=['POST'])
def besin_ara():
    if 'user_id' not in session:
        return jsonify({'error': 'Giriş yapılmamış'}), 401
    
    conn = None
    cursor = None
    try:
        arama = request.json.get('arama', '')
        conn = get_db_connection()
        
        if not conn:
            return jsonify({'error': 'Veritabanı hatası'}), 500
        
        cursor = conn.cursor()
        cursor.execute("""
            SELECT BesinID, BesinAdi, Kalori100Gram, Protein, Karbonhidrat, Yag
            FROM Besinler
            WHERE BesinAdi LIKE ?
            ORDER BY BesinAdi
        """, (f'%{arama}%',))
        
        besinler = []
        for row in cursor.fetchall():
            besinler.append({
                'besin_id': row[0],
                'besin_adi': row[1],
                'kalori_100gram': float(row[2]),
                'protein': float(row[3]) if row[3] else 0,
                'karbonhidrat': float(row[4]) if row[4] else 0,
                'yag': float(row[5]) if row[5] else 0
            })
        
        if cursor:
            cursor.close()
        if conn:
            conn.close()
        
        return jsonify(besinler)
    except Exception as e:
        if cursor:
            try:
                cursor.close()
            except:
                pass
        if conn:
            try:
                conn.close()
            except:
                pass
        print(f"Besin arama hatası: {e}")
        return jsonify({'error': 'Veritabanı hatası'}), 500

@app.route('/api/besin_ekle', methods=['POST'])
def besin_ekle():
    if 'user_id' not in session:
        return jsonify({'error': 'Giriş yapılmamış'}), 401
    
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'Geçersiz veri'}), 400
        
        besin_id = data.get('besin_id')
        gram = data.get('gram', 0)
        
        if not besin_id:
            return jsonify({'error': 'Besin ID gerekli'}), 400
        
        try:
            besin_id = int(besin_id)
            gram = float(gram)
        except (ValueError, TypeError):
            return jsonify({'error': 'Geçersiz besin ID veya gram değeri'}), 400
        
        if gram <= 0:
            return jsonify({'error': 'Gram değeri 0\'dan büyük olmalıdır'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Veritabanı bağlantı hatası'}), 500
        
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT BesinID FROM Besinler WHERE BesinID = ?", (besin_id,))
            if not cursor.fetchone():
                conn.close()
                return jsonify({'error': 'Besin bulunamadı'}), 404

            try:
                toplam_kalori = _sp_besin_ekle(conn, session['user_id'], besin_id, gram)
            except pyodbc.Error:
                kalori_row = cursor.execute(
                    "SELECT dbo.fn_KaloriHesapla(?, ?)", (besin_id, gram)
                ).fetchone()
                toplam_kalori = float(kalori_row[0]) if kalori_row else 0
                cursor.execute("""
                    INSERT INTO GunlukBesinKayitlari (KullaniciID, BesinID, Gram, ToplamKalori, Tarih)
                    VALUES (?, ?, ?, ?, ?)
                """, (session['user_id'], besin_id, gram, toplam_kalori, datetime.now()))

            conn.commit()
            conn.close()

            try:
                log_action('BESIN_EKLE', session['user_id'], f'Besin eklendi (SP): {besin_id}, {gram}g')
            except Exception:
                pass

            return jsonify({'success': True, 'kalori': toplam_kalori})
        except Exception as e:
            if conn:
                conn.rollback()
                conn.close()
            print(f"Besin ekleme hatası: {e}")
            return jsonify({'error': f'Hata: {str(e)}'}), 500
    except Exception as e:
        print(f"Genel besin ekleme hatası: {e}")
        return jsonify({'error': 'Bir hata oluştu'}), 500

@app.route('/api/favori_ekle', methods=['POST'])
def favori_ekle():
    if 'user_id' not in session:
        return jsonify({'error': 'Giriş yapılmamış'}), 401
    
    besin_id = request.json.get('besin_id')
    
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        
        # Zaten favori mi kontrol et
        cursor.execute("SELECT FavoriID FROM FavoriBesinler WHERE KullaniciID = ? AND BesinID = ?",
                      (session['user_id'], besin_id))
        if cursor.fetchone():
            conn.close()
            return jsonify({'error': 'Bu besin zaten favorilerinizde'}), 400
        
        cursor.execute("""
            INSERT INTO FavoriBesinler (KullaniciID, BesinID, EklenmeTarihi)
            VALUES (?, ?, ?)
        """, (session['user_id'], besin_id, datetime.now()))
        
        conn.commit()
        conn.close()
        
        log_action('FAVORI_EKLE', session['user_id'], f'Favori eklendi: {besin_id}')
        
        return jsonify({'success': True})
    
    return jsonify({'error': 'Hata oluştu'}), 500

@app.route('/api/favori_sil', methods=['POST'])
def favori_sil():
    if 'user_id' not in session:
        return jsonify({'error': 'Giriş yapılmamış'}), 401
    
    favori_id = request.json.get('favori_id')
    
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM FavoriBesinler WHERE FavoriID = ? AND KullaniciID = ?",
                      (favori_id, session['user_id']))
        conn.commit()
        conn.close()
        
        log_action('FAVORI_SIL', session['user_id'], f'Favori silindi: {favori_id}')
        
        return jsonify({'success': True})
    
    return jsonify({'error': 'Hata oluştu'}), 500

@app.route('/api/besin_kayit_sil', methods=['POST'])
def besin_kayit_sil():
    if 'user_id' not in session:
        return jsonify({'error': 'Giriş yapılmamış'}), 401
    
    kayit_id = request.json.get('kayit_id')
    
    conn = get_db_connection()
    if conn:
        try:
            ok = _sp_besin_kayit_sil(conn, kayit_id, session['user_id'])
            if not ok:
                cursor = conn.cursor()
                cursor.execute(
                    "DELETE FROM GunlukBesinKayitlari WHERE KayitID = ? AND KullaniciID = ?",
                    (kayit_id, session['user_id'])
                )
                ok = cursor.rowcount > 0
            conn.commit()
            conn.close()
            if ok:
                log_action('BESIN_KAYIT_SIL', session['user_id'], f'Besin kaydı silindi: {kayit_id}')
                return jsonify({'success': True})
        except Exception as e:
            conn.rollback()
            conn.close()
            return jsonify({'error': str(e)}), 500

    return jsonify({'error': 'Hata oluştu'}), 500

@app.route('/gunluk_takip')
def gunluk_takip():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = None
    cursor = None
    
    try:
        conn = get_db_connection()
        if not conn:
            return render_template('error.html', error='Veritabanı bağlantı hatası!')
        
        cursor = conn.cursor()
        
        # Bugünkü hedef
        cursor.execute("SELECT HedefKalori FROM GunlukHedefler WHERE KullaniciID = ? AND Tarih = ?",
                      (user_id, datetime.now().date()))
        hedef = cursor.fetchone()
        hedef_kalori = float(hedef[0]) if hedef and hedef[0] else 2000
        
        # Bugün alınan kalori (VIEW)
        alinan_kalori = 0
        try:
            cursor.execute("""
                SELECT ToplamAlinanKalori FROM dbo.vw_KullaniciGunlukOzet
                WHERE KullaniciID = ? AND Tarih = CAST(GETDATE() AS DATE)
            """, (user_id,))
            alinan = cursor.fetchone()
            alinan_kalori = float(alinan[0]) if alinan and alinan[0] else 0
        except Exception:
            cursor.execute("""
                SELECT SUM(ToplamKalori) FROM GunlukKaloriKayitlari
                WHERE KullaniciID = ? AND CAST(Tarih AS DATE) = CAST(GETDATE() AS DATE)
            """, (user_id,))
            alinan = cursor.fetchone()
            alinan_kalori = float(alinan[0]) if alinan and alinan[0] else 0
        
        # Bugünkü aktiviteler
        cursor.execute("""
            SELECT a.AktiviteAdi, ak.Sure, ak.HarcananKalori, ak.KayitID
            FROM AktiviteKayitlari ak
            INNER JOIN Aktiviteler a ON ak.AktiviteID = a.AktiviteID
            WHERE ak.KullaniciID = ? AND CAST(ak.Tarih AS DATE) = CAST(GETDATE() AS DATE)
            ORDER BY ak.Tarih DESC
        """, (user_id,))
        
        aktiviteler = []
        toplam_harcanan = 0
        for row in cursor.fetchall():
            aktiviteler.append({
                'aktivite_adi': row[0],
                'sure': float(row[1]),
                'harcanan_kalori': float(row[2]),
                'kayit_id': row[3]
            })
            toplam_harcanan += float(row[2])
        
        # Son 7 günün harcanan kalori verileri
        cursor.execute("""
            SELECT CAST(Tarih AS DATE) as Tarih, SUM(HarcananKalori) as ToplamHarcanan
            FROM AktiviteKayitlari
            WHERE KullaniciID = ? AND Tarih >= DATEADD(day, -7, GETDATE())
            GROUP BY CAST(Tarih AS DATE)
            ORDER BY Tarih
        """, (user_id,))
        
        harcanan_verileri = []
        for row in cursor.fetchall():
            harcanan_verileri.append({
                'tarih': row[0].strftime('%Y-%m-%d'),
                'kalori': float(row[1]) if row[1] else 0
            })
        
        # Verileri topladık, şimdi bağlantıyı kapat
        if cursor:
            cursor.close()
        if conn:
            conn.close()
        
        # Template'i render et (bağlantı kapalıyken)
        return render_template('gunluk_takip.html',
                             hedef_kalori=hedef_kalori,
                             alinan_kalori=alinan_kalori,
                             aktiviteler=aktiviteler,
                             toplam_harcanan=toplam_harcanan,
                             harcanan_verileri=json.dumps(harcanan_verileri))
    except Exception as e:
        # Hata durumunda bağlantıları kapat
        if cursor:
            try:
                cursor.close()
            except:
                pass
        if conn:
            try:
                conn.close()
            except:
                pass
        print(f"Günlük takip sayfası hatası: {e}")
        import traceback
        traceback.print_exc()
        return render_template('error.html', error=f'Bir hata oluştu: {str(e)}')

@app.route('/api/hedef_kalori_guncelle', methods=['POST'])
def hedef_kalori_guncelle():
    if 'user_id' not in session:
        return jsonify({'error': 'Giriş yapılmamış'}), 401
    
    hedef_kalori = float(request.json.get('hedef_kalori', 2000))
    
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        
        # Bugünkü hedef var mı kontrol et
        cursor.execute("SELECT HedefID FROM GunlukHedefler WHERE KullaniciID = ? AND Tarih = ?",
                      (session['user_id'], datetime.now().date()))
        hedef = cursor.fetchone()
        
        if hedef:
            cursor.execute("UPDATE GunlukHedefler SET HedefKalori = ? WHERE HedefID = ?",
                          (hedef_kalori, hedef[0]))
        else:
            cursor.execute("""
                INSERT INTO GunlukHedefler (KullaniciID, Tarih, HedefKalori)
                VALUES (?, ?, ?)
            """, (session['user_id'], datetime.now().date(), hedef_kalori))
        
        conn.commit()
        conn.close()
        
        log_action('HEDEF_GUNCELLE', session['user_id'], f'Hedef kalori güncellendi: {hedef_kalori}')
        
        return jsonify({'success': True})
    
    return jsonify({'error': 'Hata oluştu'}), 500

@app.route('/api/aktivite_ekle', methods=['POST'])
def aktivite_ekle():
    if 'user_id' not in session:
        return jsonify({'error': 'Giriş yapılmamış'}), 401
    
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'Geçersiz veri'}), 400
        
        aktivite_id = data.get('aktivite_id')
        sure = data.get('sure', 0)
        
        if not aktivite_id:
            return jsonify({'error': 'Aktivite ID gerekli'}), 400
        
        try:
            aktivite_id = int(aktivite_id)
            sure = float(sure)
        except (ValueError, TypeError):
            return jsonify({'error': 'Geçersiz aktivite ID veya süre değeri'}), 400
        
        if sure <= 0:
            return jsonify({'error': 'Süre değeri 0\'dan büyük olmalıdır'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Veritabanı bağlantı hatası'}), 500
        
        try:
            cursor = conn.cursor()
            
            # Aktivite bilgilerini al
            cursor.execute("SELECT KaloriDakika FROM Aktiviteler WHERE AktiviteID = ?", (aktivite_id,))
            aktivite = cursor.fetchone()
            
            if not aktivite:
                conn.close()
                return jsonify({'error': 'Aktivite bulunamadı'}), 404
            
            # Decimal'ı float'a çevir
            kalori_dakika = float(aktivite[0])
            harcanan_kalori = kalori_dakika * sure
            
            cursor.execute("""
                INSERT INTO AktiviteKayitlari (KullaniciID, AktiviteID, Sure, HarcananKalori, Tarih)
                VALUES (?, ?, ?, ?, ?)
            """, (session['user_id'], aktivite_id, sure, harcanan_kalori, datetime.now()))
            
            conn.commit()
            conn.close()
            
            try:
                log_action('AKTIVITE_EKLE', session['user_id'], f'Aktivite eklendi: {aktivite_id}, {sure} dakika')
            except:
                pass
            
            return jsonify({'success': True, 'harcanan_kalori': harcanan_kalori})
        except Exception as e:
            if conn:
                conn.rollback()
                conn.close()
            print(f"Aktivite ekleme hatası: {e}")
            return jsonify({'error': f'Hata: {str(e)}'}), 500
    except Exception as e:
        print(f"Genel aktivite ekleme hatası: {e}")
        return jsonify({'error': 'Bir hata oluştu'}), 500

@app.route('/api/aktivite_kayit_sil', methods=['POST'])
def aktivite_kayit_sil():
    if 'user_id' not in session:
        return jsonify({'error': 'Giriş yapılmamış'}), 401
    
    kayit_id = request.json.get('kayit_id')
    
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM AktiviteKayitlari WHERE KayitID = ? AND KullaniciID = ?",
                      (kayit_id, session['user_id']))
        conn.commit()
        conn.close()
        
        log_action('AKTIVITE_KAYIT_SIL', session['user_id'], f'Aktivite kaydı silindi: {kayit_id}')
        
        return jsonify({'success': True})
    
    return jsonify({'error': 'Hata oluştu'}), 500

@app.route('/api/aktiviteler', methods=['GET'])
def aktiviteler_listesi():
    conn = get_db_connection()
    if conn:
        cursor = conn.cursor()
        cursor.execute("SELECT AktiviteID, AktiviteAdi, KaloriDakika FROM Aktiviteler ORDER BY AktiviteAdi")
        
        aktiviteler = []
        for row in cursor.fetchall():
            aktiviteler.append({
                'aktivite_id': row[0],
                'aktivite_adi': row[1],
                'kalori_dakika': float(row[2])
            })
        
        conn.close()
        return jsonify(aktiviteler)
    
    return jsonify({'error': 'Hata oluştu'}), 500

@app.route('/profil')
def profil():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    user_id = session['user_id']
    conn = None
    cursor = None
    
    try:
        conn = get_db_connection()
        if not conn:
            return render_template('error.html', error='Veritabanı bağlantı hatası!')
        
        cursor = conn.cursor()
        cursor.execute("""
            SELECT KullaniciAdi, Mail, Boy, Kilo, Yas
            FROM Kullanicilar
            WHERE KullaniciID = ?
        """, (user_id,))
        
        user = cursor.fetchone()
        
        # Verileri aldık, şimdi bağlantıyı kapat
        if cursor:
            cursor.close()
        if conn:
            conn.close()
        
        if user:
            # Template'i render et (bağlantı kapalıyken)
            return render_template('profil.html',
                                 kullanici_adi=user[0],
                                 mail=user[1],
                                 boy=float(user[2]),
                                 kilo=float(user[3]),
                                 yas=int(user[4]))
        else:
            return redirect(url_for('login'))
    except Exception as e:
        # Hata durumunda bağlantıları kapat
        if cursor:
            try:
                cursor.close()
            except:
                pass
        if conn:
            try:
                conn.close()
            except:
                pass
        print(f"Profil sayfası hatası: {e}")
        import traceback
        traceback.print_exc()
        return render_template('error.html', error=f'Bir hata oluştu: {str(e)}')

@app.route('/api/profil_guncelle', methods=['POST'])
def profil_guncelle():
    if 'user_id' not in session:
        return jsonify({'error': 'Giriş yapılmamış'}), 401
    
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'Geçersiz veri'}), 400
        
        mail = data.get('mail', '').strip()
        boy_str = data.get('boy', '')
        kilo_str = data.get('kilo', '')
        yas_str = data.get('yas', '')
        sifre = data.get('sifre', '')
        sifre_tekrar = data.get('sifre_tekrar', '')
        
        # Validasyon
        if not mail:
            return jsonify({'error': 'E-posta adresi gerekli'}), 400
        
        if '@' not in mail or '.' not in mail:
            return jsonify({'error': 'Geçerli bir e-posta adresi giriniz'}), 400
        
        try:
            boy = float(boy_str)
            kilo = float(kilo_str)
            yas = int(yas_str)
        except (ValueError, TypeError):
            return jsonify({'error': 'Boy, kilo ve yaş sayısal değer olmalıdır'}), 400
        
        if boy <= 0 or boy > 300:
            return jsonify({'error': 'Boy değeri 0-300 cm arasında olmalıdır'}), 400
        
        if kilo <= 0 or kilo > 500:
            return jsonify({'error': 'Kilo değeri 0-500 kg arasında olmalıdır'}), 400
        
        if yas <= 0 or yas > 150:
            return jsonify({'error': 'Yaş değeri 0-150 arasında olmalıdır'}), 400
        
        if sifre and sifre != sifre_tekrar:
            return jsonify({'error': 'Şifreler eşleşmiyor'}), 400
        
        if sifre and len(sifre) < 6:
            return jsonify({'error': 'Şifre en az 6 karakter olmalıdır'}), 400
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Veritabanı bağlantı hatası'}), 500
        
        try:
            cursor = conn.cursor()
            
            # Mail kontrolü (başka kullanıcıda var mı?)
            cursor.execute("SELECT KullaniciID FROM Kullanicilar WHERE Mail = ? AND KullaniciID != ?", 
                         (mail, session['user_id']))
            if cursor.fetchone():
                conn.close()
                return jsonify({'error': 'Bu e-posta adresi başka bir kullanıcı tarafından kullanılıyor'}), 400
            
            if sifre:
                hashed_password = bcrypt.generate_password_hash(sifre).decode('utf-8')
                cursor.execute("""
                    UPDATE Kullanicilar
                    SET Mail = ?, Boy = ?, Kilo = ?, Yas = ?, Sifre = ?
                    WHERE KullaniciID = ?
                """, (mail, boy, kilo, yas, hashed_password, session['user_id']))
            else:
                cursor.execute("""
                    UPDATE Kullanicilar
                    SET Mail = ?, Boy = ?, Kilo = ?, Yas = ?
                    WHERE KullaniciID = ?
                """, (mail, boy, kilo, yas, session['user_id']))
            
            conn.commit()
            conn.close()
            
            try:
                log_action('PROFIL_GUNCELLE', session['user_id'], 'Profil bilgileri güncellendi')
            except:
                pass
            
            return jsonify({'success': True})
        except Exception as e:
            if conn:
                conn.rollback()
                conn.close()
            print(f"Profil güncelleme hatası: {e}")
            return jsonify({'error': f'Hata: {str(e)}'}), 500
    except Exception as e:
        print(f"Genel profil güncelleme hatası: {e}")
        return jsonify({'error': 'Bir hata oluştu'}), 500

@app.route('/diyet_listesi')
@login_required
def diyet_listesi():
    if not kullanici_yetkisi_var('DIYET_YONET'):
        return render_template('error.html', error='Diyet listesi yetkiniz bulunmuyor.')

    user_id = session['user_id']
    conn = get_db_connection()
    if not conn:
        return render_template('error.html', error='Veritabanı bağlantı hatası!')

    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT dl.DiyetID, dl.ListeAdi, dl.Aciklama,
                   ISNULL(SUM(dod.Kalori), 0) AS ToplamKalori,
                   COUNT(dod.DetayID) AS OgunSayisi
            FROM DiyetListeleri dl
            LEFT JOIN DiyetOgunDetaylari dod ON dl.DiyetID = dod.DiyetID
            WHERE dl.KullaniciID = ?
            GROUP BY dl.DiyetID, dl.ListeAdi, dl.Aciklama, dl.OlusturmaTarihi
            ORDER BY dl.OlusturmaTarihi DESC
        """, (user_id,))
        diyet_listeleri = [{
            'diyet_id': row[0],
            'liste_adi': row[1],
            'aciklama': row[2] or '',
            'toplam_kalori': float(row[3]),
            'ogun_sayisi': int(row[4])
        } for row in cursor.fetchall()]
        conn.close()
        return render_template('diyet_listesi.html', diyet_listeleri=diyet_listeleri)
    except Exception as e:
        if conn:
            conn.close()
        return render_template('error.html', error=f'Diyet listeleri yüklenemedi: {e}')


@app.route('/diyet/<int:diyet_id>')
@login_required
def diyet_detay(diyet_id):
    if not kullanici_yetkisi_var('DIYET_YONET'):
        return render_template('error.html', error='Diyet listesi yetkiniz bulunmuyor.')

    user_id = session['user_id']
    conn = get_db_connection()
    if not conn:
        return render_template('error.html', error='Veritabanı bağlantı hatası!')

    ogunler = [
        ('Kahvaltı', 'Kahvalti'),
        ('Öğle Yemeği', 'Ogle'),
        ('Akşam Yemeği', 'Aksam'),
        ('Ara Öğün', 'AraOgun'),
    ]

    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT DiyetID, ListeAdi, Aciklama FROM DiyetListeleri
            WHERE DiyetID = ? AND KullaniciID = ?
        """, (diyet_id, user_id))
        row = cursor.fetchone()
        if not row:
            conn.close()
            return render_template('error.html', error='Diyet listesi bulunamadı.')

        liste = {'diyet_id': row[0], 'liste_adi': row[1], 'aciklama': row[2] or ''}

        cursor.execute("""
            SELECT DetayID, OgunTipi, BesinAdi, Gram, Kalori
            FROM DiyetOgunDetaylari WHERE DiyetID = ?
            ORDER BY OgunTipi, SiraNo
        """, (diyet_id,))

        ogun_gruplari = {k: [] for _, k in ogunler}
        ogun_toplamlari = {k: 0 for _, k in ogunler}
        toplam_kalori = 0
        for d in cursor.fetchall():
            ogun_gruplari.setdefault(d[1], []).append({
                'detay_id': d[0],
                'besin_adi': d[2],
                'gram': float(d[3]),
                'kalori': float(d[4]),
            })
            ogun_toplamlari[d[1]] = ogun_toplamlari.get(d[1], 0) + float(d[4])
            toplam_kalori += float(d[4])

        conn.close()
        return render_template(
            'diyet_detay.html',
            liste=liste,
            ogunler=ogunler,
            ogun_gruplari=ogun_gruplari,
            ogun_toplamlari=ogun_toplamlari,
            toplam_kalori=toplam_kalori,
        )
    except Exception as e:
        if conn:
            conn.close()
        return render_template('error.html', error=str(e))


@app.route('/api/diyet_listesi_olustur', methods=['POST'])
def api_diyet_listesi_olustur():
    if 'user_id' not in session:
        return jsonify({'error': 'Giriş yapılmamış'}), 401
    if not kullanici_yetkisi_var('DIYET_YONET'):
        return jsonify({'error': 'Yetkisiz'}), 403

    data = request.json or {}
    liste_adi = (data.get('liste_adi') or '').strip()
    aciklama = (data.get('aciklama') or '').strip() or None
    if not liste_adi:
        return jsonify({'error': 'Liste adı gerekli'}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Veritabanı hatası'}), 500

    try:
        cursor = conn.cursor()
        try:
            row = cursor.execute("""
                DECLARE @DiyetID INT;
                EXEC dbo.sp_DiyetListesiOlustur @KullaniciID=?, @ListeAdi=?, @Aciklama=?,
                    @DiyetID=@DiyetID OUTPUT;
                SELECT @DiyetID;
            """, (session['user_id'], liste_adi, aciklama)).fetchone()
            diyet_id = int(row[0]) if row else None
        except pyodbc.Error:
            cursor.execute("""
                INSERT INTO DiyetListeleri (KullaniciID, ListeAdi, Aciklama)
                OUTPUT INSERTED.DiyetID VALUES (?, ?, ?)
            """, (session['user_id'], liste_adi, aciklama))
            diyet_id = cursor.fetchone()[0]

        conn.commit()
        conn.close()
        log_action('DIYET_OLUSTUR', session['user_id'], f'Diyet listesi: {liste_adi}')
        return jsonify({'success': True, 'diyet_id': diyet_id})
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'error': str(e)}), 500


@app.route('/api/diyet_listesi_sil', methods=['POST'])
def api_diyet_listesi_sil():
    if 'user_id' not in session:
        return jsonify({'error': 'Giriş yapılmamış'}), 401
    diyet_id = request.json.get('diyet_id')
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Veritabanı hatası'}), 500
    try:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                DECLARE @Basarili BIT;
                EXEC dbo.sp_DiyetListesiSil @DiyetID=?, @KullaniciID=?, @Basarili=@Basarili OUTPUT;
            """, (diyet_id, session['user_id']))
        except pyodbc.Error:
            cursor.execute(
                "DELETE FROM DiyetListeleri WHERE DiyetID = ? AND KullaniciID = ?",
                (diyet_id, session['user_id'])
            )
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'error': str(e)}), 500


@app.route('/api/diyet_ogun_ekle', methods=['POST'])
def api_diyet_ogun_ekle():
    if 'user_id' not in session:
        return jsonify({'error': 'Giriş yapılmamış'}), 401
    data = request.json or {}
    diyet_id = data.get('diyet_id')
    ogun_tipi = data.get('ogun_tipi')
    besin_adi = (data.get('besin_adi') or '').strip()
    gram = float(data.get('gram', 0))
    besin_id = data.get('besin_id')
    kalori = data.get('kalori')

    if not diyet_id or not ogun_tipi or not besin_adi or gram <= 0:
        return jsonify({'error': 'Eksik veya geçersiz veri'}), 400

    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Veritabanı hatası'}), 500

    try:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                DECLARE @DetayID INT;
                EXEC dbo.sp_DiyetOgunEkle
                    @DiyetID=?, @KullaniciID=?, @OgunTipi=?, @BesinID=?,
                    @BesinAdi=?, @Gram=?, @Kalori=?, @DetayID=@DetayID OUTPUT;
            """, (
                diyet_id, session['user_id'], ogun_tipi, besin_id,
                besin_adi, gram, kalori
            ))
        except pyodbc.Error:
            if besin_id and kalori is None:
                k = cursor.execute(
                    "SELECT dbo.fn_KaloriHesapla(?, ?)", (besin_id, gram)
                ).fetchone()
                kalori = float(k[0]) if k else 0
            elif kalori is None:
                kalori = 0
            cursor.execute("""
                INSERT INTO DiyetOgunDetaylari (DiyetID, OgunTipi, BesinID, BesinAdi, Gram, Kalori)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (diyet_id, ogun_tipi, besin_id, besin_adi, gram, kalori))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'error': str(e)}), 500


@app.route('/api/diyet_ogun_sil', methods=['POST'])
def api_diyet_ogun_sil():
    if 'user_id' not in session:
        return jsonify({'error': 'Giriş yapılmamış'}), 401
    detay_id = request.json.get('detay_id')
    conn = get_db_connection()
    if not conn:
        return jsonify({'error': 'Veritabanı hatası'}), 500
    try:
        cursor = conn.cursor()
        try:
            cursor.execute("""
                DECLARE @Basarili BIT;
                EXEC dbo.sp_DiyetOgunDetaySil @DetayID=?, @KullaniciID=?, @Basarili=@Basarili OUTPUT;
            """, (detay_id, session['user_id']))
        except pyodbc.Error:
            cursor.execute("""
                DELETE d FROM DiyetOgunDetaylari d
                INNER JOIN DiyetListeleri dl ON d.DiyetID = dl.DiyetID
                WHERE d.DetayID = ? AND dl.KullaniciID = ?
            """, (detay_id, session['user_id']))
        conn.commit()
        conn.close()
        return jsonify({'success': True})
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({'error': str(e)}), 500


@app.route('/admin')
@admin_required
def admin_panel():
    conn = get_db_connection()
    if not conn:
        return render_template('error.html', error='Veritabanı bağlantı hatası!')
    cursor = conn.cursor()
    cursor.execute("""
        SELECT k.KullaniciID, k.KullaniciAdi, k.Mail, r.RolAdi, k.KayitTarihi
        FROM Kullanicilar k
        LEFT JOIN Roller r ON k.RolID = r.RolID
        ORDER BY k.KayitTarihi DESC
    """)
    kullanicilar = [{
        'id': r[0], 'kullanici_adi': r[1], 'mail': r[2],
        'rol': r[3] or 'Kullanici', 'kayit': r[4]
    } for r in cursor.fetchall()]
    conn.close()
    return render_template('admin.html', kullanicilar=kullanicilar)


@app.route('/logout')
def logout():
    if 'user_id' in session:
        log_action('CIKIS', session['user_id'], 'Kullanıcı çıkış yaptı')
        session.clear()
    return redirect(url_for('login'))

def log_action(aksiyon_tipi, kullanici_id, aciklama):
    """Log kaydı oluştur"""
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO Loglar (KullaniciID, AksiyonTipi, Aciklama, Tarih)
                VALUES (?, ?, ?, ?)
            """, (kullanici_id, aksiyon_tipi, aciklama, datetime.now()))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Log kayıt hatası: {e}")

@app.route('/test_db')
def test_db():
    """Veritabanı bağlantısını test et"""
    conn = get_db_connection()
    if conn:
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT @@VERSION")
            version = cursor.fetchone()[0]
            
            # Tabloları kontrol et
            cursor.execute("""
                SELECT TABLE_NAME 
                FROM INFORMATION_SCHEMA.TABLES 
                WHERE TABLE_TYPE = 'BASE TABLE'
                ORDER BY TABLE_NAME
            """)
            tables = [row[0] for row in cursor.fetchall()]
            
            conn.close()
            return f"""
            <h1>Veritabanı Bağlantısı Başarılı!</h1>
            <h2>SQL Server Versiyonu:</h2>
            <p>{version}</p>
            <h2>Mevcut Tablolar ({len(tables)} adet):</h2>
            <ul>
                {' '.join([f'<li>{table}</li>' for table in tables])}
            </ul>
            <h2>Session Bilgisi:</h2>
            <p>User ID: {session.get('user_id', 'Yok')}</p>
            <p>Kullanıcı Adı: {session.get('kullanici_adi', 'Yok')}</p>
            """
        except Exception as e:
            if conn:
                conn.close()
            import traceback
            return f"<h1>Veritabanı Hatası</h1><pre>{str(e)}\n{traceback.format_exc()}</pre>"
    else:
        return "<h1>Veritabanı Bağlantı Hatası</h1><p>Bağlantı kurulamadı. Lütfen app.py dosyasındaki bağlantı bilgilerini kontrol edin.</p>"

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
