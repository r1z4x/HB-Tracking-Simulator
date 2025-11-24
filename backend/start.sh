#!/bin/bash

echo "HubSpot Visitor Tracking Backend Başlatılıyor..."
echo ""

# Virtual environment kontrolü
if [ ! -d "venv" ]; then
    echo "Virtual environment oluşturuluyor..."
    python3 -m venv venv
fi

# Virtual environment'ı aktif et
echo "Virtual environment aktif ediliyor..."
source venv/bin/activate

# Bağımlılıkları yükle
echo "Bağımlılıklar yükleniyor..."
pip install -r requirements.txt

# .env dosyası kontrolü
if [ ! -f ".env" ]; then
    echo ""
    echo "⚠️  UYARI: .env dosyası bulunamadı!"
    echo "Lütfen .env dosyası oluşturun ve HUBSPOT_API_KEY değerini ekleyin."
    echo ""
    echo "Örnek .env dosyası:"
    echo "HUBSPOT_API_KEY=your-api-key-here"
    echo ""
fi

# Backend'i başlat
echo ""
echo "Backend başlatılıyor..."
echo "http://localhost:5000 adresinde çalışacak"
echo ""
python app.py

