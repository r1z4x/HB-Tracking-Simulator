# HubSpot Visitor Tracking

Bu proje, web sitesi ziyaretçilerinin eylemlerini takip edip HubSpot'ta timeline olarak görüntülemek için geliştirilmiştir.

## Özellikler

- **Visitor ID Tracking**: Her ziyaretçiye benzersiz bir ID atanır ve localStorage'da saklanır
- **Eylem Takibi**: 
  - Form doldurma
  - Email gönderme
  - Buton tıklama
  - Report indirme
- **HubSpot Entegrasyonu**: Tüm eylemler HubSpot engagements API'si ile timeline'a eklenir
- **Email Bağlama**: Email girildiğinde, tüm önceki eylemler o contact'a bağlanır

## Proje Yapısı

```
HB-Trackings/
├── backend/          # Flask backend uygulaması
│   ├── app.py       # Ana Flask uygulaması
│   └── requirements.txt
├── frontend/         # Vue.js frontend uygulaması
│   ├── src/
│   │   ├── App.vue
│   │   ├── main.js
│   │   └── style.css
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
└── README.md
```

## Kurulum

### Gereksinimler

- Python 3.11+ (pyenv kullanıyorsanız: `pyenv install 3.11.6`)
- Node.js 16+ ve npm
- HubSpot hesabı ve Private App API key

### Backend (Flask)

1. **Backend dizinine gidin:**
```bash
cd backend
```

2. **Virtual environment oluşturun:**
```bash
python3 -m venv venv
```

3. **Virtual environment'ı aktif edin:**
```bash
source venv/bin/activate  # macOS/Linux
# Windows: venv\Scripts\activate
```

**⚠️ ÖNEMLİ - pyenv Kullanıcıları için:**
Eğer `python` komutu pyenv Python'unu kullanıyorsa (venv aktif olsa bile), şu yöntemlerden birini kullanın:

**Yöntem 1: Venv'in Python'unu doğrudan kullanın**
```bash
./venv/bin/python app.py
# veya
./venv/bin/python -m flask run
```

**Yöntem 2: Venv'i yeniden aktif edin**
```bash
deactivate  # Eğer aktifse
source venv/bin/activate
which python  # Şunu göstermeli: .../backend/venv/bin/python
python app.py
```

**Yöntem 3: Start script kullanın**
```bash
bash start.sh
```

4. **Bağımlılıkları yükleyin:**
```bash
pip install -r requirements.txt
```

5. **`.env` dosyası oluşturun ve HubSpot API key'inizi ekleyin:**
```bash
# .env dosyası oluşturun
echo "HUBSPOT_API_KEY=your-api-key-here" > .env
```

Veya manuel olarak `.env` dosyası oluşturup içine şunu yazın:
```
HUBSPOT_API_KEY=pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
```

6. **Backend'i çalıştırın:**

**Seçenek A: Python ile doğrudan çalıştırma (Önerilen)**
```bash
python app.py
```

**Seçenek B: Flask CLI ile çalıştırma**
```bash
python -m flask run
# veya
./venv/bin/python -m flask run
```

**Seçenek C: Start script ile**
```bash
bash start.sh
```

Backend `http://localhost:5000` adresinde çalışacaktır.

**Sorun Giderme - Backend Kurulumu:**

- **"flask: command not found" hatası:** `python -m flask run` veya `python app.py` kullanın
- **"No module named flask" hatası:** Venv aktif değil veya `python` komutu yanlış Python'u kullanıyor. `./venv/bin/python app.py` kullanın
- **pyenv ile sorun yaşıyorsanız:** `./venv/bin/python` ile doğrudan venv'in Python'unu kullanın

### Frontend (Vue.js)

1. **Frontend dizinine gidin:**
```bash
cd frontend
```

2. **Bağımlılıkları yükleyin:**
```bash
npm install
```

3. **Frontend'i çalıştırın:**
```bash
npm run dev
```

Frontend genellikle `http://localhost:5173` (Vite default port) adresinde çalışacaktır. Terminal çıktısında tam adresi görebilirsiniz.

## HubSpot Kurulumu

### 1. API Key Oluşturma

1. HubSpot hesabınıza giriş yapın
2. Settings > Integrations > Private Apps
3. Yeni bir Private App oluşturun
4. **ÖNEMLİ:** Şu izinleri mutlaka verin:
   - `crm.objects.contacts.read` ✅
   - `crm.objects.contacts.write` ✅
   - `engagements.read` ✅
   - `engagements.write` ✅

5. Private App'i kaydedin ve **Access Token**'ı kopyalayın

6. Backend dizininde `.env` dosyası oluşturun:
   ```bash
   cd backend
   echo "HUBSPOT_API_KEY=your-access-token-here" > .env
   ```
   
   Veya manuel olarak `.env` dosyası oluşturup içine şunu yazın:
   ```
   HUBSPOT_API_KEY=pat-na1-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
   ```

**⚠️ UYARI:** 
- API key'i asla git'e commit etmeyin (`.env` dosyası `.gitignore`'da olmalı)
- Eğer 403 hatası alıyorsanız, Private App'inizin izinlerini kontrol edin
- Eğer 401 hatası alıyorsanız, API key'in doğru olduğundan emin olun

### 2. Custom Property Oluşturma (Opsiyonel)

Visitor ID'yi kaydetmek için bir custom property oluşturabilirsiniz:

1. Settings > Properties > Contact properties
2. Yeni property oluşturun:
   - Internal name: `visitor_id`
   - Label: `Visitor ID`
   - Type: Single-line text

**Not**: Eğer custom property oluşturmazsanız, kod visitor_id'yi kaydetmeye çalışacak ama hata verebilir. Bu durumda bu kısmı kaldırabilir veya property'yi oluşturabilirsiniz.

## Kullanım

1. Her iki uygulamayı da çalıştırın (backend ve frontend)
2. Tarayıcıda `http://localhost:3000` adresine gidin
3. Otomatik olarak bir Visitor ID oluşturulacak
4. Farklı eylemleri deneyin:
   - Form doldurup gönderin
   - Email gönderin
   - Butona tıklayın
   - En sonunda email girerek report indirin
5. Email girdiğinizde, tüm eylemler HubSpot'ta o contact'ın timeline'ında görünecektir

## API Endpoints

### `POST /api/visitor/create`
Yeni bir visitor oluşturur.

**Response:**
```json
{
  "visitor_id": "uuid-string"
}
```

### `POST /api/visitor/<visitor_id>/action`
Visitor'ın bir eylemini kaydeder.

**Request Body:**
```json
{
  "action_type": "form_submit|email_send|button_click|report_download",
  "metadata": {
    "description": "Eylem açıklaması"
  }
}
```

### `POST /api/visitor/<visitor_id>/email`
Visitor'a email bağlar ve tüm eylemleri contact'a aktarır.

**Request Body:**
```json
{
  "email": "user@example.com"
}
```

### `GET /api/visitor/<visitor_id>`
Visitor bilgilerini getirir.

## HubSpot Timeline'da Görüntüleme

Email girdikten sonra:

1. HubSpot hesabınıza gidin
2. Contacts > [Email adresiniz]
3. Contact'ın timeline sekmesine gidin
4. Tüm eylemlerinizi görebilirsiniz:
   - Form submissions
   - Email engagements
   - Notes (buton tıklamaları ve report indirmeleri)

## Notlar

- Production ortamında visitor_sessions için bir database (PostgreSQL, MongoDB, vb.) kullanılmalıdır
- HubSpot API rate limit'lerine dikkat edin
- Custom property oluşturmadan önce API key'inizin gerekli izinlere sahip olduğundan emin olun

## Test

### Backend API Test

Backend'in çalışıp çalışmadığını test etmek için:

```bash
cd backend
python test_endpoint.py
```

Bu script tüm endpoint'leri test eder ve sonuçları gösterir.

### HubSpot API Key Test

HubSpot API key'inizin doğru çalışıp çalışmadığını test etmek için:

```bash
cd backend
python check_hubspot.py
```

Bu script:
- API key'in tanımlı olup olmadığını kontrol eder
- Contacts API izinlerini test eder
- Engagements API izinlerini test eder
- Hata durumunda çözüm önerileri sunar

## Sorun Giderme

### "Eylem kaydedilemedi" hatası

Bu hata için şu adımları izleyin:

1. **Backend loglarını kontrol edin:**
   - Backend terminalinde `[DEBUG]` ve `[ERROR]` mesajlarını kontrol edin
   - Hangi adımda hata olduğunu görebilirsiniz

2. **Backend'in çalıştığını doğrulayın:**
   ```bash
   curl http://localhost:5000/api/health
   ```

3. **Test scriptini çalıştırın:**
   ```bash
   cd backend
   python test_endpoint.py
   ```

4. **Tarayıcı console'unu kontrol edin:**
   - F12 tuşuna basın
   - Console sekmesinde hata mesajlarını kontrol edin
   - Network sekmesinde API isteklerini kontrol edin

5. **CORS sorunları:**
   - Backend'in `flask-cors` ile çalıştığından emin olun
   - Frontend'in `vite.config.js` dosyasındaki proxy ayarlarını kontrol edin

### "Visitor oluşturulamadı" hatası

Bu hata genellikle backend'in çalışmamasından kaynaklanır. Şu adımları izleyin:

1. **Backend'in çalıştığını kontrol edin:**
   ```bash
   # Yeni terminal açın
   cd backend
   python app.py
   ```
   
   Veya başlatma scriptini kullanın:
   ```bash
   cd backend
   ./start.sh
   ```

2. **Backend'in erişilebilir olduğunu test edin:**
   ```bash
   curl http://localhost:5000/health
   # veya tarayıcıda: http://localhost:5000/health
   ```

3. **Port çakışması kontrolü:**
   - Backend port 5000'de çalışmalı
   - Başka bir uygulama port 5000'i kullanıyorsa, `app.py` dosyasındaki port numarasını değiştirin

4. **Bağımlılıkları kontrol edin:**
   ```bash
   cd backend
   pip install -r requirements.txt
   ```

5. **Console loglarını kontrol edin:**
   - Tarayıcı console'unda (F12) hata mesajlarını kontrol edin
   - Backend terminalinde hata mesajlarını kontrol edin

### "Visitor not found" hatası
- LocalStorage'ı temizleyip sayfayı yenileyin
- Yeni bir visitor ID oluşturulacaktır

### HubSpot API hataları

#### 403 Forbidden hatası
Bu hata genellikle API key izinlerinin yetersiz olduğunu gösterir:

1. **Private App izinlerini kontrol edin:**
   - HubSpot > Settings > Integrations > Private Apps
   - Private App'inizi seçin
   - "Scopes" sekmesine gidin
   - Şu izinlerin aktif olduğundan emin olun:
     - `crm.objects.contacts.read`
     - `crm.objects.contacts.write`
     - `engagements.read`
     - `engagements.write`

2. **API key'in doğru olduğunu kontrol edin:**
   ```bash
   # Backend dizininde
   cat .env
   # HUBSPOT_API_KEY=pat-na1-... şeklinde olmalı
   ```

3. **Private App'i yeniden oluşturun:**
   - Bazen izinler güncellenmesi için Private App'in yeniden oluşturulması gerekir
   - Yeni Access Token'ı `.env` dosyasına ekleyin

#### 401 Unauthorized hatası
- API key yanlış veya geçersiz
- `.env` dosyasındaki `HUBSPOT_API_KEY` değerini kontrol edin
- Access Token'ı Private App sayfasından yeniden kopyalayın

#### Diğer HubSpot hataları
- HubSpot API status sayfasını kontrol edin: https://status.hubspot.com/
- API rate limit'lerini kontrol edin
- Backend loglarında detaylı hata mesajlarını kontrol edin

### CORS hataları
- Backend'de flask-cors yüklü olduğundan emin olun
- Frontend ve backend'in farklı portlarda çalıştığından emin olun
- Backend'in `host='0.0.0.0'` ile çalıştığından emin olun

### Network/Connection hataları
- Backend'in `http://localhost:5000` adresinde çalıştığından emin olun
- Firewall veya antivirus yazılımının bağlantıyı engellemediğinden emin olun
- Frontend'in `vite.config.js` dosyasındaki proxy ayarlarının doğru olduğundan emin olun

