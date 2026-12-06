# Randevu Sistemi

İşletmelerin (berber, kuaför vb.) randevularını yönetebileceği bir platformun backend'i.
Müşteriler uygun saatleri görüp randevu alır, işletme sahipleri personel, hizmet ve randevularını yönetir.

## Özellikler

- Kullanıcı kaydı ve girişi (JWT ile kimlik doğrulama)
- İşletme, personel ve hizmet yönetimi (sadece işletme sahibi)
- Personelin çalışma saatlerine göre boş saatleri (slot) listeleme
- Randevu oluşturma, çakışma kontrolü, iptal
- Randevu durumunu güncelleme (tamamlandı / gelmedi)
- Sık gelmeyen (no-show) müşterileri listeleme

## Kullanılan Teknolojiler

- Python, FastAPI
- PostgreSQL (ORM yok, psycopg ile doğrudan SQL)
- pwdlib (argon2) ile şifre hashleme, PyJWT ile token
- pytest ile testler

## Kurulum

1. Depoyu klonla:
   ```
   git clone https://github.com/akablacklight/randevu_sistemi.git
   cd randevu_sistemi
   ```
2. Sanal ortam oluştur ve etkinleştir (Windows PowerShell):
   ```
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```
3. Bağımlılıkları yükle:
   ```
   pip install -r requirements.txt
   ```
4. PostgreSQL'de bir veritabanı oluştur ve `sql/` klasöründeki dosyaları sırayla (001'den 006'ya) çalıştır.
5. Proje kök klasöründe `.env` dosyası oluştur:
   ```
   DATABASE_URL=postgresql://kullanici:sifre@localhost:5432/veritabani_adi
   SECRET_KEY=uzun-ve-rastgele-bir-anahtar
   ```

## Çalıştırma

```
fastapi dev app/main.py
```
API belgeleri: http://127.0.0.1:8000/docs

## Testler

```
py -m pytest -v
```

## Yol Haritası

- [x] Backend API
- [x] Testler ve kod iyileştirmeleri
- [ ] React web sitesi (müşteri tarafı + işletme paneli)
- [ ] Sektör şablonları ve akıllı araçlar
- [ ] Docker, yayına alma, mobil işletme paneli