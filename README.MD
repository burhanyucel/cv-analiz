# CV Analiz Aracı

AI destekli CV analiz uygulaması. PDF CV'nizi yükleyin, Gemini AI güçlü ve zayıf yönlerinizi analiz etsin.

## 🚀 Canlı Demo
https://cv-analiz-xxxx.onrender.com/static/index.html

## 🛠 Teknolojiler
- Python + FastAPI
- Google Gemini AI
- SQLite + SQLAlchemy
- JWT Authentication
- PDF okuma (pypdf)
- HTML/CSS/JavaScript

## ⚙️ Özellikler
- Kullanıcı kayıt ve giriş sistemi
- PDF CV yükleme ve analiz
- Her kullanıcı sadece kendi analizlerini görür
- Geçmiş analizler kaydedilir

## 🔧 Kurulum
1. Repoyu klonla
2. `pip install -r requirements.txt`
3. `.env` dosyası oluştur: `GEMINI_API_KEY=your_key`
4. `uvicorn main:app --reload`