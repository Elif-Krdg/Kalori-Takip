"""
Gelişmiş veritabanı nesnelerini (DCL, VIEW, TRIGGER, SP, diyet tabloları) uygular.
Önce database_setup.sql veya create_database.py ile temel şemayı kurun.
"""
import os
import re
import pyodbc

SERVER = 'DESKTOP-VM8D3DS\\SQL2EXPRESS'
DATABASE = 'KaloriTakip'
DRIVER = '{ODBC Driver 17 for SQL Server}'


def get_db_connection():
    conn_str = f'DRIVER={DRIVER};SERVER={SERVER};DATABASE={DATABASE};Trusted_Connection=yes;'
    return pyodbc.connect(conn_str, timeout=30)


def split_batches(sql_text):
    batches = []
    current = []
    for line in sql_text.splitlines():
        if re.match(r'^\s*GO\s*$', line, re.IGNORECASE):
            batch = '\n'.join(current).strip()
            if batch:
                batches.append(batch)
            current = []
        else:
            current.append(line)
    batch = '\n'.join(current).strip()
    if batch:
        batches.append(batch)
    return batches


def apply_sql_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        sql_text = f.read()

    batches = split_batches(sql_text)
    conn = get_db_connection()
    cursor = conn.cursor()
    ok = 0
    errors = []

    print(f'Toplam {len(batches)} SQL batch işlenecek...\n')

    for i, batch in enumerate(batches, 1):
        preview = batch[:60].replace('\n', ' ')
        try:
            cursor.execute(batch)
            while cursor.nextset():
                pass
            conn.commit()
            ok += 1
            print(f'  [{i}/{len(batches)}] OK: {preview}...')
        except pyodbc.Error as e:
            conn.rollback()
            msg = str(e)
            if 'already exists' in msg.lower() or 'zaten var' in msg.lower():
                ok += 1
                print(f'  [{i}/{len(batches)}] ATLANDI (zaten mevcut): {preview}...')
            else:
                errors.append((i, preview, msg))
                print(f'  [{i}/{len(batches)}] HATA: {preview}...')
                print(f'         {msg}')

    cursor.close()
    conn.close()

    print(f'\nTamamlandı: {ok}/{len(batches)} batch başarılı.')
    if errors:
        print(f'{len(errors)} batch hata verdi.')
        return False
    return True


if __name__ == '__main__':
    base = os.path.dirname(os.path.abspath(__file__))
    sql_path = os.path.join(base, 'database_advanced.sql')
    if not os.path.exists(sql_path):
        print(f'Dosya bulunamadı: {sql_path}')
        exit(1)
    print('=' * 55)
    print('Kalori Takip - Gelişmiş DB Kurulumu')
    print('=' * 55)
    if apply_sql_file(sql_path):
        print('\n[OK] Gelişmiş veritabanı nesneleri uygulandı.')
    else:
        print('\n[!] Bazı batchler hata verdi. SSMS ile kontrol edin.')
        exit(1)
