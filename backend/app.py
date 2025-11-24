from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
import os
import requests
from datetime import datetime
import uuid
from io import BytesIO
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import logging
import sys
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
    PDF_AVAILABLE = True
except ImportError:
    PDF_AVAILABLE = False

# Debug mode kontrolü
DEBUG_MODE = os.getenv('DEBUG', 'true').lower() == 'true'

app = Flask(__name__)

# Debug modunda detaylı logging
if DEBUG_MODE:
    logging.basicConfig(
        level=logging.DEBUG,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    app.logger.setLevel(logging.DEBUG)
    print("[DEBUG] Debug mode ENABLED - Detailed logging active")
else:
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    app.logger.setLevel(logging.INFO)

# Request logging middleware (debug modunda)
@app.before_request
def log_request_info():
    if DEBUG_MODE:
        app.logger.debug('=' * 60)
        app.logger.debug(f'Request: {request.method} {request.path}')
        app.logger.debug(f'Headers: {dict(request.headers)}')
        if request.is_json:
            app.logger.debug(f'JSON Body: {request.json}')
        elif request.data:
            app.logger.debug(f'Raw Body: {request.data.decode("utf-8")[:200]}')

@app.after_request
def log_response_info(response):
    if DEBUG_MODE:
        app.logger.debug(f'Response: {response.status_code}')
        if response.is_json:
            app.logger.debug(f'Response JSON: {response.get_json()}')
        app.logger.debug('=' * 60)
    return response

# CORS yapılandırması - frontend ile iletişim için
# Development için tüm localhost ve 127.0.0.1 varyasyonlarına izin ver
CORS(app, 
     resources={
         r"/api/*": {
             "origins": [
                 "http://localhost:3000", 
                 "http://localhost:5173", 
                 "http://127.0.0.1:3000", 
                 "http://127.0.0.1:5173",
                 "http://localhost:5000",
                 "http://127.0.0.1:5000"
             ],
             "methods": ["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
             "allow_headers": ["Content-Type", "Authorization", "X-Requested-With"]
         },
         r"/health": {
             "origins": "*"
         },
         r"/api/health": {
             "origins": "*"
         }
     },
     supports_credentials=True)

# HubSpot API Configuration
HUBSPOT_API_KEY = os.getenv('HUBSPOT_API_KEY', 'your-api-key-here')
HUBSPOT_BASE_URL = 'https://api.hubapi.com'

# In-memory storage for visitor tracking (production'da database kullanılmalı)
visitor_sessions = {}

def create_engagement(visitor_id, engagement_type, metadata):
    """HubSpot'a engagement (timeline event) oluştur"""
    # API key kontrolü
    if not HUBSPOT_API_KEY or HUBSPOT_API_KEY == 'your-api-key-here':
        print("[WARNING] HubSpot API key not configured. Skipping engagement creation.")
        return None
    
    url = f'{HUBSPOT_BASE_URL}/engagements/v1/engagements'
    
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {HUBSPOT_API_KEY}'
    }
    
    # Engagement type mapping
    # Not: HubSpot Engagements API v1'de FORM_SUBMISSION direkt oluşturulamaz
    # Form submission'lar HubSpot Forms API ile yapılır
    # Bu yüzden form_submit'i NOTE olarak kaydediyoruz
    engagement_type_map = {
        'form_submit': 'NOTE',  # FORM_SUBMISSION API v1'de desteklenmiyor
        'email_send': 'NOTE',   # EMAIL engagement'ı farklı şekilde oluşturulmalı
        'email_sent': 'NOTE',   # Email gönderildi (backend'den)
        'report_download': 'NOTE',
        'pdf_render': 'NOTE',   # PDF render edildi
        'button_click': 'NOTE'
    }
    
    engagement_type_id = engagement_type_map.get(engagement_type, 'NOTE')
    
    print(f"[DEBUG] Engagement type mapping: {engagement_type} -> {engagement_type_id}")
    
    # Metadata formatı engagement type'a göre değişir
    description = metadata.get('description', '')
    action_label = {
        'form_submit': 'Form Dolduruldu',
        'email_send': 'Email Gönderildi',
        'email_sent': 'Email Gönderildi',
        'report_download': 'Report İndirildi',
        'pdf_render': 'PDF Render Edildi',
        'button_click': 'Buton Tıklandı'
    }.get(engagement_type, 'Eylem')
    
    # NOTE engagement için metadata formatı
    metadata_payload = {
        "body": f"{action_label}: {description}\nVisitor ID: {visitor_id}"
    }
    
    payload = {
        "engagement": {
            "active": True,
            "type": engagement_type_id,
            "timestamp": int(datetime.now().timestamp() * 1000)
        },
        "associations": {
            "contactIds": [],
            "companyIds": [],
            "dealIds": [],
            "ownerIds": []
        },
        "metadata": metadata_payload
    }
    
    try:
        print(f"[DEBUG] Sending engagement to HubSpot: type={engagement_type_id}, payload={payload}")
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        
        if response.status_code in [200, 201]:
            print(f"[SUCCESS] Engagement created in HubSpot: {response.json().get('engagement', {}).get('id')}")
            return response.json()
        elif response.status_code == 403:
            error_msg = "HubSpot API: 403 Forbidden - API key geçersiz veya izinler yetersiz"
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Response: {response.text}")
            return {'error': error_msg, 'status_code': 403}
        elif response.status_code == 401:
            error_msg = "HubSpot API: 401 Unauthorized - API key yanlış"
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Response: {response.text}")
            return {'error': error_msg, 'status_code': 401}
        elif response.status_code == 400:
            # 400 hatası için detaylı log
            error_detail = "Bad Request - Gönderilen veri formatı hatalı"
            try:
                error_response = response.json()
                if 'message' in error_response:
                    error_detail = error_response['message']
                elif 'errors' in error_response:
                    error_detail = str(error_response['errors'])
            except:
                error_detail = response.text[:200]
            
            error_msg = f"HubSpot API: 400 Bad Request - {error_detail}"
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Request payload: {payload}")
            print(f"[ERROR] Response: {response.text}")
            return {'error': error_msg, 'status_code': 400, 'detail': error_detail}
        else:
            error_msg = f"HubSpot API Error: {response.status_code}"
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Request payload: {payload}")
            print(f"[ERROR] Response: {response.text}")
            return {'error': error_msg, 'status_code': response.status_code}
    except requests.exceptions.Timeout:
        error_msg = "HubSpot API: Timeout - İstek zaman aşımına uğradı"
        print(f"[ERROR] {error_msg}")
        return {'error': error_msg}
    except Exception as e:
        error_msg = f"HubSpot API Error: {str(e)}"
        print(f"[ERROR] {error_msg}")
        return {'error': error_msg}

def create_or_update_contact(email, visitor_id):
    """Email ile contact oluştur veya güncelle ve visitor ID'yi custom property olarak kaydet"""
    # API key kontrolü
    if not HUBSPOT_API_KEY or HUBSPOT_API_KEY == 'your-api-key-here':
        print("[WARNING] HubSpot API key not configured. Skipping contact creation.")
        return None
    
    url = f'{HUBSPOT_BASE_URL}/crm/v3/objects/contacts'
    
    headers = {
        'Content-Type': 'application/json',
        'Authorization': f'Bearer {HUBSPOT_API_KEY}'
    }
    
    # Önce contact'ı email ile ara
    search_url = f'{HUBSPOT_BASE_URL}/crm/v3/objects/contacts/search'
    search_payload = {
        "filterGroups": [
            {
                "filters": [
                    {
                        "propertyName": "email",
                        "operator": "EQ",
                        "value": email
                    }
                ]
            }
        ],
        "properties": ["email", "firstname", "lastname"]
    }
    
    try:
        search_response = requests.post(search_url, json=search_payload, headers=headers, timeout=10)
        
        if search_response.status_code == 200:
            results = search_response.json().get('results', [])
            if results:
                # Contact var, güncelle
                contact_id = results[0]['id']
                update_url = f'{HUBSPOT_BASE_URL}/crm/v3/objects/contacts/{contact_id}'
                # visitor_id property'si olmayabilir, sadece email ile güncelle
                update_payload = {
                    "properties": {
                        # visitor_id custom property olmayabilir, bu yüzden kaldırıyoruz
                        # "visitor_id": visitor_id
                    }
                }
                update_response = requests.patch(update_url, json=update_payload, headers=headers, timeout=10)
                if update_response.status_code in [200, 201]:
                    print(f"[SUCCESS] Contact updated: {contact_id}")
                    return contact_id
            else:
                # Yeni contact oluştur
                create_payload = {
                    "properties": {
                        "email": email
                        # visitor_id custom property olmayabilir
                        # "visitor_id": visitor_id
                    }
                }
                create_response = requests.post(url, json=create_payload, headers=headers, timeout=10)
                if create_response.status_code in [200, 201]:
                    contact_id = create_response.json().get('id')
                    print(f"[SUCCESS] Contact created: {contact_id}")
                    return contact_id
        elif search_response.status_code == 403:
            error_msg = "HubSpot API: 403 Forbidden - Contact API izinleri yetersiz"
            print(f"[ERROR] {error_msg}")
            print(f"[ERROR] Response: {search_response.text}")
            return None
        elif search_response.status_code == 401:
            error_msg = "HubSpot API: 401 Unauthorized - API key yanlış"
            print(f"[ERROR] {error_msg}")
            return None
        else:
            print(f"[ERROR] HubSpot Contact API Error: {search_response.status_code} - {search_response.text}")
        return None
    except requests.exceptions.Timeout:
        print(f"[ERROR] HubSpot API: Timeout - Contact işlemi zaman aşımına uğradı")
        return None
    except Exception as e:
        print(f"[ERROR] Error creating/updating contact: {str(e)}")
        return None

def associate_engagement_with_contact(engagement_id, contact_id):
    """Engagement'ı contact'a bağla"""
    # API key kontrolü
    if not HUBSPOT_API_KEY or HUBSPOT_API_KEY == 'your-api-key-here':
        return False
    
    url = f'{HUBSPOT_BASE_URL}/engagements/v1/engagements/{engagement_id}/associations/CONTACT/{contact_id}'
    
    headers = {
        'Authorization': f'Bearer {HUBSPOT_API_KEY}'
    }
    
    try:
        response = requests.put(url, headers=headers, timeout=10)
        if response.status_code in [200, 201]:
            print(f"[SUCCESS] Engagement {engagement_id} associated with contact {contact_id}")
            return True
        else:
            print(f"[ERROR] Failed to associate engagement: {response.status_code} - {response.text}")
            return False
    except Exception as e:
        print(f"[ERROR] Error associating engagement: {str(e)}")
        return False

@app.route('/api/visitor/create', methods=['POST'])
def create_visitor():
    """Yeni visitor oluştur"""
    try:
        visitor_id = str(uuid.uuid4())
        visitor_sessions[visitor_id] = {
            'created_at': datetime.now().isoformat(),
            'actions': [],
            'email': None
        }
        return jsonify({'visitor_id': visitor_id}), 200
    except Exception as e:
        print(f"Error creating visitor: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/visitor/<visitor_id>/action', methods=['POST'])
def track_action(visitor_id):
    """Visitor'ın bir eylemini kaydet"""
    try:
        print(f"[DEBUG] Track action request for visitor: {visitor_id}")
        print(f"[DEBUG] Request method: {request.method}")
        print(f"[DEBUG] Request content type: {request.content_type}")
        print(f"[DEBUG] Request data: {request.data}")
        
        # Request data kontrolü
        if not request.json:
            print(f"[ERROR] No JSON data in request")
            return jsonify({'error': 'Request body is required', 'success': False}), 400
        
        data = request.json
        print(f"[DEBUG] Parsed JSON data: {data}")
        
        action_type = data.get('action_type')  # form_submit, email_send, report_download, button_click
        metadata = data.get('metadata', {})
        
        if not action_type:
            print(f"[ERROR] action_type missing in request")
            return jsonify({'error': 'action_type is required', 'success': False}), 400
        
        # Visitor kontrolü
        if visitor_id not in visitor_sessions:
            # Eğer visitor yoksa, yeni bir session oluştur (fallback)
            visitor_sessions[visitor_id] = {
                'created_at': datetime.now().isoformat(),
                'actions': [],
                'email': None
            }
            print(f"Warning: Visitor {visitor_id} not found, created new session")
        
        # Eylemi session'a kaydet (her zaman başarılı olmalı)
        action = {
            'type': action_type,
            'timestamp': datetime.now().isoformat(),
            'metadata': metadata
        }
        visitor_sessions[visitor_id]['actions'].append(action)
        print(f"[SUCCESS] Action saved locally: {action_type} for visitor {visitor_id}")
        
        # HubSpot'a engagement oluştur (opsiyonel - hata olsa bile devam et)
        visitor_data = visitor_sessions[visitor_id]
        contact_id = None
        engagement = None
        engagement_error = None
        
        try:
            if visitor_data.get('email'):
                print(f"[DEBUG] Creating/updating contact for email: {visitor_data['email']}")
                contact_id = create_or_update_contact(visitor_data['email'], visitor_id)
                print(f"[DEBUG] Contact ID: {contact_id}")
            
            print(f"[DEBUG] Creating engagement in HubSpot...")
            engagement = create_engagement(visitor_id, action_type, metadata)
            
            # Engagement bir dict olabilir (hata durumunda)
            if isinstance(engagement, dict) and 'error' in engagement:
                engagement_error = engagement.get('error', 'Unknown error')
                engagement = None
            elif engagement:
                print(f"[DEBUG] Engagement created: {engagement.get('engagement', {}).get('id')}")
            else:
                engagement_error = "Engagement oluşturulamadı"
            
            if engagement and contact_id:
                engagement_id = engagement.get('engagement', {}).get('id')
                if engagement_id:
                    print(f"[DEBUG] Associating engagement {engagement_id} with contact {contact_id}")
                    associate_engagement_with_contact(engagement_id, contact_id)
        except Exception as e:
            engagement_error = str(e)
            print(f"[WARNING] HubSpot engagement error (action still saved locally): {engagement_error}")
            import traceback
            traceback.print_exc()
        
        # Hata mesajını daha açıklayıcı yap
        if engagement_error:
            if '403' in str(engagement_error) or 'Forbidden' in str(engagement_error):
                error_detail = "HubSpot API key geçersiz veya izinler yetersiz. Lütfen .env dosyasını kontrol edin."
            elif '401' in str(engagement_error) or 'Unauthorized' in str(engagement_error):
                error_detail = "HubSpot API key yanlış. Lütfen .env dosyasındaki HUBSPOT_API_KEY değerini kontrol edin."
            else:
                error_detail = engagement_error
        else:
            error_detail = None
        
        response_data = {
            'success': True,
            'action': action,
            'engagement_created': engagement is not None and not isinstance(engagement, dict),
            'engagement_error': error_detail,
            'message': 'Action saved successfully' + (f' (HubSpot: {error_detail})' if error_detail else '')
        }
        
        print(f"[SUCCESS] Returning response: {response_data}")
        return jsonify(response_data), 200
        
    except Exception as e:
        print(f"Error tracking action: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': str(e),
            'success': False
        }), 500

@app.route('/api/visitor/<visitor_id>/email', methods=['POST'])
def set_visitor_email(visitor_id):
    """Visitor'a email bağla ve tüm eylemleri contact'a aktar"""
    data = request.json
    email = data.get('email')
    
    if not email:
        return jsonify({'error': 'Email is required'}), 400
    
    if visitor_id not in visitor_sessions:
        return jsonify({'error': 'Visitor not found'}), 404
    
    # Email'i kaydet
    visitor_sessions[visitor_id]['email'] = email
    
    # Contact oluştur/güncelle
    contact_id = create_or_update_contact(email, visitor_id)
    
    if contact_id:
        # Tüm önceki eylemleri contact'a bağla
        for action in visitor_sessions[visitor_id]['actions']:
            engagement = create_engagement(visitor_id, action['type'], action.get('metadata', {}))
            if engagement:
                engagement_id = engagement.get('engagement', {}).get('id')
                if engagement_id:
                    associate_engagement_with_contact(engagement_id, contact_id)
    
    return jsonify({
        'success': True,
        'contact_id': contact_id,
        'email': email
    })

@app.route('/api/visitor/<visitor_id>', methods=['GET'])
def get_visitor(visitor_id):
    """Visitor bilgilerini getir"""
    try:
        if visitor_id not in visitor_sessions:
            # Eğer visitor yoksa, boş bir session döndür
            return jsonify({
                'created_at': datetime.now().isoformat(),
                'actions': [],
                'email': None,
                'warning': 'Visitor session not found, created new'
            }), 200
        
        return jsonify(visitor_sessions[visitor_id]), 200
    except Exception as e:
        print(f"Error getting visitor: {str(e)}")
        return jsonify({'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    """Health check"""
    return jsonify({'status': 'ok'})

@app.route('/api/health', methods=['GET'])
def api_health():
    """API Health check"""
    return jsonify({
        'status': 'ok',
        'backend': 'running',
        'visitor_sessions_count': len(visitor_sessions)
    })

@app.route('/api/visitor/<visitor_id>/pdf/render', methods=['POST'])
def render_pdf(visitor_id):
    """PDF render et ve tracking hook'u çalıştır"""
    try:
        data = request.json or {}
        pdf_title = data.get('title', 'Visitor Report')
        pdf_content = data.get('content', f'Report for visitor {visitor_id}')
        
        # Visitor kontrolü
        if visitor_id not in visitor_sessions:
            visitor_sessions[visitor_id] = {
                'created_at': datetime.now().isoformat(),
                'actions': [],
                'email': None
            }
        
        # PDF oluştur
        buffer = BytesIO()
        
        if PDF_AVAILABLE:
            # ReportLab ile PDF oluştur
            p = canvas.Canvas(buffer, pagesize=letter)
            width, height = letter
            
            # PDF içeriği
            p.setFont("Helvetica-Bold", 16)
            p.drawString(100, height - 100, pdf_title)
            
            p.setFont("Helvetica", 12)
            y_position = height - 150
            lines = pdf_content.split('\n')
            for line in lines[:20]:  # İlk 20 satır
                if y_position < 100:
                    p.showPage()
                    y_position = height - 100
                p.drawString(100, y_position, line[:80])  # Satır başına 80 karakter
                y_position -= 20
            
            p.setFont("Helvetica", 10)
            p.drawString(100, 50, f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            p.drawString(100, 30, f"Visitor ID: {visitor_id}")
            
            p.save()
        else:
            # Basit text-based PDF (fallback)
            buffer.write(f"%PDF-1.4\n1 0 obj\n<<\n/Type /Catalog\n>>\nendobj\n".encode())
        
        buffer.seek(0)
        
        # Tracking hook: PDF render edildi
        metadata = {
            'description': f'PDF render edildi: {pdf_title}',
            'pdf_title': pdf_title,
            'timestamp': datetime.now().isoformat()
        }
        
        action = {
            'type': 'pdf_render',
            'timestamp': datetime.now().isoformat(),
            'metadata': metadata
        }
        visitor_sessions[visitor_id]['actions'].append(action)
        print(f"[SUCCESS] PDF render action saved: {visitor_id}")
        
        # HubSpot'a engagement oluştur
        visitor_data = visitor_sessions[visitor_id]
        contact_id = None
        engagement = None
        engagement_error = None
        
        try:
            if visitor_data.get('email'):
                contact_id = create_or_update_contact(visitor_data['email'], visitor_id)
            
            engagement = create_engagement(visitor_id, 'pdf_render', metadata)
            
            if isinstance(engagement, dict) and 'error' in engagement:
                engagement_error = engagement.get('error', 'Unknown error')
                engagement = None
            
            if engagement and contact_id:
                engagement_id = engagement.get('engagement', {}).get('id')
                if engagement_id:
                    associate_engagement_with_contact(engagement_id, contact_id)
        except Exception as e:
            engagement_error = str(e)
            print(f"[WARNING] HubSpot engagement error: {engagement_error}")
        
        # PDF'i döndür
        return send_file(
            buffer,
            mimetype='application/pdf',
            as_attachment=True,
            download_name=f'report_{visitor_id}_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
        )
        
    except Exception as e:
        print(f"Error rendering PDF: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': str(e),
            'success': False
        }), 500

@app.route('/api/visitor/<visitor_id>/email/send', methods=['POST'])
def send_email_with_tracking(visitor_id):
    """Email gönder ve tracking hook'u çalıştır"""
    try:
        data = request.json
        if not data:
            return jsonify({'error': 'Request body is required', 'success': False}), 400
        
        to_email = data.get('to')
        subject = data.get('subject', 'Visitor Report')
        body = data.get('body', '')
        pdf_data = data.get('pdf_data')  # Base64 encoded PDF (opsiyonel)
        
        if not to_email:
            return jsonify({'error': 'Email address (to) is required', 'success': False}), 400
        
        # Visitor kontrolü
        if visitor_id not in visitor_sessions:
            visitor_sessions[visitor_id] = {
                'created_at': datetime.now().isoformat(),
                'actions': [],
                'email': None
            }
        
        # Email gönderme (simüle edilmiş veya gerçek)
        email_sent = False
        email_error = None
        
        # SMTP ayarları (opsiyonel - environment variables'dan alınabilir)
        smtp_host = os.getenv('SMTP_HOST', 'smtp.gmail.com')
        smtp_port = int(os.getenv('SMTP_PORT', '587'))
        smtp_user = os.getenv('SMTP_USER', '')
        smtp_password = os.getenv('SMTP_PASSWORD', '')
        from_email = os.getenv('FROM_EMAIL', smtp_user)
        
        if smtp_user and smtp_password:
            try:
                # Gerçek email gönderme
                msg = MIMEMultipart()
                msg['From'] = from_email
                msg['To'] = to_email
                msg['Subject'] = subject
                msg.attach(MIMEText(body, 'plain'))
                
                # PDF ekle (varsa)
                if pdf_data:
                    try:
                        import base64
                        pdf_bytes = base64.b64decode(pdf_data)
                        attachment = MIMEBase('application', 'pdf')
                        attachment.set_payload(pdf_bytes)
                        encoders.encode_base64(attachment)
                        attachment.add_header(
                            'Content-Disposition',
                            f'attachment; filename=report_{visitor_id}.pdf'
                        )
                        msg.attach(attachment)
                    except Exception as e:
                        print(f"[WARNING] PDF attachment error: {str(e)}")
                
                server = smtplib.SMTP(smtp_host, smtp_port)
                server.starttls()
                server.login(smtp_user, smtp_password)
                server.send_message(msg)
                server.quit()
                
                email_sent = True
                print(f"[SUCCESS] Email sent to {to_email}")
            except Exception as e:
                email_error = str(e)
                print(f"[ERROR] Email sending failed: {email_error}")
                # Simüle edilmiş gönderim (development için)
                email_sent = True
                print(f"[INFO] Email sending simulated (SMTP not configured properly)")
        else:
            # SMTP yapılandırılmamış - simüle edilmiş gönderim
            email_sent = True
            print(f"[INFO] Email sending simulated (SMTP not configured)")
        
        # Tracking hook: Email gönderildi
        metadata = {
            'description': f'Email gönderildi: {to_email} - {subject}',
            'to': to_email,
            'subject': subject,
            'email_sent': email_sent,
            'email_error': email_error,
            'timestamp': datetime.now().isoformat()
        }
        
        action = {
            'type': 'email_sent',
            'timestamp': datetime.now().isoformat(),
            'metadata': metadata
        }
        visitor_sessions[visitor_id]['actions'].append(action)
        print(f"[SUCCESS] Email sent action saved: {visitor_id}")
        
        # Email'i visitor'a bağla (eğer henüz bağlı değilse)
        if not visitor_sessions[visitor_id].get('email'):
            visitor_sessions[visitor_id]['email'] = to_email
        
        # HubSpot'a engagement oluştur
        contact_id = None
        engagement = None
        engagement_error = None
        
        try:
            # Contact oluştur/güncelle
            contact_id = create_or_update_contact(to_email, visitor_id)
            
            # Engagement oluştur
            engagement = create_engagement(visitor_id, 'email_sent', metadata)
            
            if isinstance(engagement, dict) and 'error' in engagement:
                engagement_error = engagement.get('error', 'Unknown error')
                engagement = None
            
            if engagement and contact_id:
                engagement_id = engagement.get('engagement', {}).get('id')
                if engagement_id:
                    associate_engagement_with_contact(engagement_id, contact_id)
        except Exception as e:
            engagement_error = str(e)
            print(f"[WARNING] HubSpot engagement error: {engagement_error}")
        
        response_data = {
            'success': True,
            'email_sent': email_sent,
            'email_error': email_error,
            'action': action,
            'engagement_created': engagement is not None and not isinstance(engagement, dict),
            'engagement_error': engagement_error,
            'contact_id': contact_id
        }
        
        return jsonify(response_data), 200
        
    except Exception as e:
        print(f"Error sending email: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'error': str(e),
            'success': False
        }), 500

if __name__ == '__main__':
    print("=" * 50)
    print("HubSpot Visitor Tracking Backend")
    print("=" * 50)
    print(f"Server starting on http://0.0.0.0:5000")
    print(f"Accessible via: http://localhost:5000 or http://127.0.0.1:5000")
    print(f"Debug Mode: {'ENABLED' if DEBUG_MODE else 'DISABLED'}")
    print(f"HubSpot API Key: {'Set' if HUBSPOT_API_KEY != 'your-api-key-here' else 'NOT SET (check .env file)'}")
    print("=" * 50)
    
    # Debug modunda daha detaylı çalıştır
    app.run(
        debug=DEBUG_MODE,
        use_reloader=DEBUG_MODE,  # Auto-reload on code changes
        use_debugger=DEBUG_MODE,   # Interactive debugger
        port=5000,
        host='0.0.0.0'
    )

