"""
HubSpot API bağlantısını test etmek için script
"""
import os
import requests
from dotenv import load_dotenv
from datetime import datetime

# .env dosyasını yükle
load_dotenv()

HUBSPOT_API_KEY = os.getenv('HUBSPOT_API_KEY', 'your-api-key-here')
HUBSPOT_BASE_URL = 'https://api.hubapi.com'

def test_api_key():
    """API key'in geçerli olup olmadığını test et"""
    print("=" * 60)
    print("HubSpot API Key Test")
    print("=" * 60)
    print()
    
    if not HUBSPOT_API_KEY or HUBSPOT_API_KEY == 'your-api-key-here':
        print("❌ HATA: HUBSPOT_API_KEY .env dosyasında tanımlı değil!")
        print()
        print("Çözüm:")
        print("1. backend/.env dosyası oluşturun")
        print("2. İçine şunu yazın: HUBSPOT_API_KEY=your-token-here")
        return False
    
    print(f"✓ API Key bulundu: {HUBSPOT_API_KEY[:20]}...")
    print()
    
    # Test 1: Contacts API
    print("Test 1: Contacts API izinleri kontrol ediliyor...")
    url = f'{HUBSPOT_BASE_URL}/crm/v3/objects/contacts'
    headers = {
        'Authorization': f'Bearer {HUBSPOT_API_KEY}'
    }
    
    try:
        response = requests.get(url, headers=headers, params={'limit': 1}, timeout=10)
        if response.status_code == 200:
            print("✓ Contacts API: OK (read izni var)")
        elif response.status_code == 403:
            print("❌ Contacts API: 403 Forbidden - İzin yetersiz")
            print("   Çözüm: Private App'te 'crm.objects.contacts.read' iznini verin")
        elif response.status_code == 401:
            print("❌ Contacts API: 401 Unauthorized - API key yanlış")
        else:
            print(f"❌ Contacts API: {response.status_code} - {response.text}")
    except Exception as e:
        print(f"❌ Contacts API hatası: {str(e)}")
    
    print()
    
    # Test 2: Engagements API (POST ile test - gerçek kullanım gibi)
    print("Test 2: Engagements API izinleri kontrol ediliyor...")
    url = f'{HUBSPOT_BASE_URL}/engagements/v1/engagements'
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {HUBSPOT_API_KEY}'
    }
    
    # Test engagement payload'u oluştur
    payload = {
        "engagement": {
            "active": True,
            "type": "NOTE",
            "timestamp": int(datetime.now().timestamp() * 1000)
        },
        "associations": {
            "contactIds": [],
            "companyIds": [],
            "dealIds": [],
            "ownerIds": []
        },
        "metadata": {
            "body": "Test engagement - API izin kontrolü"
        }
    }
    
    try:
        # POST isteği yap (gerçek kullanım gibi)
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        if response.status_code in [200, 201]:
            print("✓ Engagements API: OK (write izni var)")
            # Test engagement'ı silmek için (opsiyonel)
            engagement_id = response.json().get('engagement', {}).get('id')
            if engagement_id:
                delete_url = f'{HUBSPOT_BASE_URL}/engagements/v1/engagements/{engagement_id}'
                requests.delete(delete_url, headers={'Authorization': f'Bearer {HUBSPOT_API_KEY}'}, timeout=10)
        elif response.status_code == 403:
            print("❌ Engagements API: 403 Forbidden - İzin yetersiz")
            print("   Çözüm: Private App'te 'engagements.write' iznini verin")
            print(f"   Detay: {response.text[:200]}")
        elif response.status_code == 401:
            print("❌ Engagements API: 401 Unauthorized - API key yanlış")
        elif response.status_code == 405:
            print("❌ Engagements API: 405 Method Not Allowed")
            print("   Bu hata genellikle API endpoint'inin yanlış olduğunu gösterir")
            print("   HubSpot API versiyonunu kontrol edin")
        else:
            print(f"❌ Engagements API: {response.status_code}")
            print(f"   Response: {response.text[:200]}")
    except Exception as e:
        print(f"❌ Engagements API hatası: {str(e)}")
    
    print()
    print("=" * 60)
    print("Test tamamlandı!")
    print("=" * 60)
    print()
    print("Not: Eğer Engagements API 403 hatası veriyorsa:")
    print("1. HubSpot > Settings > Integrations > Private Apps")
    print("2. Private App'inizi seçin")
    print("3. Scopes sekmesinde 'engagements.write' iznini verin")
    print("4. Private App'i kaydedin ve yeni token alın (gerekirse)")
    print("5. Yeni token'ı .env dosyasına ekleyin")
    
    return True

if __name__ == "__main__":
    try:
        test_api_key()
    except KeyboardInterrupt:
        print("\n\nTest iptal edildi.")
    except Exception as e:
        print(f"\n\nBeklenmeyen hata: {str(e)}")

