<template>
  <div class="container">
    <header>
      <h1>HubSpot Visitor Tracking Demo</h1>
      <div class="visitor-info" v-if="visitorId">
        <p>Visitor ID: <strong>{{ visitorId }}</strong></p>
        <p v-if="email">Email: <strong>{{ email }}</strong></p>
      </div>
      <div class="reset-section">
        <button @click="resetAll" class="reset-button" :disabled="isProcessing">
          🔄 Tümünü Sıfırla
        </button>
        <p class="reset-info">LocalStorage ve tüm verileri temizler, yeni visitor oluşturur</p>
      </div>
    </header>

    <div class="actions-section">
      <h2>Eylemler</h2>
      
      <div class="action-card">
        <h3>Form Doldurma</h3>
        <form @submit.prevent="submitForm">
          <input 
            v-model="formData.name" 
            type="text" 
            placeholder="İsim" 
            required
          />
          <input 
            v-model="formData.phone" 
            type="tel" 
            placeholder="Telefon" 
            required
          />
          <button type="submit">Formu Gönder</button>
        </form>
      </div>

      <div class="action-card">
        <h3>Email Gönderme</h3>
        <form @submit.prevent="sendEmail">
          <input 
            v-model="emailData.to" 
            type="email" 
            placeholder="Alıcı Email" 
            required
          />
          <textarea 
            v-model="emailData.message" 
            placeholder="Mesaj" 
            required
          ></textarea>
          <button type="submit">Email Gönder</button>
        </form>
      </div>

      <div class="action-card">
        <h3>Buton Tıklama</h3>
        <button @click="trackButtonClick" class="track-button">
          Bu Butona Tıkla
        </button>
        <p class="click-count">Tıklama Sayısı: {{ clickCount }}</p>
      </div>

      <div class="action-card">
        <h3>PDF Render & Email Gönderme</h3>
        <form @submit.prevent="renderPdfAndSendEmail">
          <input 
            v-model="reportEmail" 
            type="email" 
            placeholder="Email adresiniz (zorunlu)" 
            required
          />
          <input 
            v-model="pdfTitle" 
            type="text" 
            placeholder="PDF Başlığı (opsiyonel)" 
          />
          <textarea 
            v-model="pdfContent" 
            placeholder="PDF İçeriği (opsiyonel)"
            rows="3"
          ></textarea>
          <button type="submit" :disabled="isProcessing">
            {{ isProcessing ? 'İşleniyor...' : 'PDF Render Et ve Email Gönder' }}
          </button>
        </form>
        <p class="info">PDF render edilir ve email gönderilir. Her iki işlem de HubSpot timeline'ına kaydedilir.</p>
      </div>
    </div>

    <div class="timeline-section" v-if="actions.length > 0">
      <h2>Eylem Geçmişi</h2>
      <div class="timeline">
        <div 
          v-for="(action, index) in actions" 
          :key="index" 
          class="timeline-item"
        >
          <div class="timeline-marker"></div>
          <div class="timeline-content">
            <h4>{{ getActionName(action.type) }}</h4>
            <p>{{ action.timestamp }}</p>
            <p v-if="action.metadata.description" class="metadata">
              {{ action.metadata.description }}
            </p>
          </div>
        </div>
      </div>
    </div>

    <div class="status-message" v-if="statusMessage">
      <p :class="statusType">{{ statusMessage }}</p>
    </div>

    <!-- Backend Connection Status -->
    <div class="connection-status" :class="{ 'connected': backendConnected, 'disconnected': !backendConnected }">
      <span class="status-indicator"></span>
      <span class="status-text">
        {{ backendConnected ? 'Backend Bağlı' : 'Backend Bağlantısı Yok' }}
      </span>
    </div>
  </div>
</template>

<script>
import axios from 'axios'

const API_BASE = '/api'

// Axios default ayarları
axios.defaults.timeout = 10000
axios.defaults.headers.common['Content-Type'] = 'application/json'

export default {
  name: 'App',
  data() {
    return {
      visitorId: null,
      email: null,
      formData: {
        name: '',
        phone: ''
      },
      emailData: {
        to: '',
        message: ''
      },
      reportEmail: '',
      pdfTitle: 'Visitor Report',
      pdfContent: '',
      clickCount: 0,
      actions: [],
      statusMessage: '',
      statusType: 'success',
      isProcessing: false,
      backendConnected: false,
      connectionCheckInterval: null
    }
  },
  async mounted() {
    // Backend bağlantısını kontrol et
    await this.checkBackendConnection()
    
    // Periyodik bağlantı kontrolü (30 saniyede bir)
    this.connectionCheckInterval = setInterval(() => {
      this.checkBackendConnection()
    }, 30000)
    
    await this.initializeVisitor()
    await this.loadVisitorData()
  },
  beforeUnmount() {
    // Interval'i temizle
    if (this.connectionCheckInterval) {
      clearInterval(this.connectionCheckInterval)
    }
  },
  methods: {
    async checkBackendConnection() {
      try {
        // Önce /api/health endpoint'ini dene
        const response = await axios.get(`${API_BASE}/health`, {
          timeout: 3000,
          validateStatus: function (status) {
            return status >= 200 && status < 500
          }
        })
        if (response.data && response.data.status === 'ok') {
          this.backendConnected = true
          console.log('Backend connection: OK')
          return true
        }
        // Eğer /api/health çalışmazsa, direkt backend'e dene
        const directResponse = await axios.get('http://127.0.0.1:5000/api/health', {
          timeout: 3000,
          validateStatus: function (status) {
            return status >= 200 && status < 500
          }
        })
        if (directResponse.data && directResponse.data.status === 'ok') {
          this.backendConnected = true
          console.log('Backend connection: OK (direct)')
          return true
        }
      } catch (error) {
        this.backendConnected = false
        console.warn('Backend connection check failed:', error.message)
        // Detaylı hata loglama
        if (error.response) {
          console.warn('Response status:', error.response.status)
          console.warn('Response data:', error.response.data)
        } else if (error.request) {
          console.warn('No response received:', error.request)
        }
        return false
      }
      return false
    },
    
    async initializeVisitor() {
      // LocalStorage'dan visitor ID'yi kontrol et
      let storedVisitorId = localStorage.getItem('visitor_id')
      
      if (!storedVisitorId) {
        // Yeni visitor oluştur
        try {
          const response = await axios.post(`${API_BASE}/visitor/create`, {}, {
            timeout: 5000
          })
          
          if (response.data && response.data.visitor_id) {
            storedVisitorId = response.data.visitor_id
            localStorage.setItem('visitor_id', storedVisitorId)
            this.showStatus('Visitor oluşturuldu!', 'success')
          } else {
            throw new Error('Geçersiz yanıt')
          }
        } catch (error) {
          console.error('Visitor oluşturma hatası:', error)
          
          let errorMessage = 'Visitor oluşturulamadı'
          if (error.code === 'ECONNREFUSED' || error.message.includes('Network Error') || error.message.includes('Failed to fetch')) {
            this.backendConnected = false
            errorMessage = 'Backend bağlantı hatası. Backend çalışıyor mu? (http://localhost:5000)'
          } else if (error.response) {
            errorMessage = `Backend hatası: ${error.response.status} - ${error.response.statusText}`
          } else if (error.message) {
            errorMessage = `Hata: ${error.message}`
          }
          
          this.showStatus(errorMessage, 'error')
          
          // Fallback: Local bir visitor ID oluştur (backend olmadan da çalışabilmesi için)
          storedVisitorId = 'local_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9)
          localStorage.setItem('visitor_id', storedVisitorId)
          this.visitorId = storedVisitorId
          this.showStatus('Offline mod: Local visitor ID kullanılıyor', 'error')
          return
        }
      }
      
      this.visitorId = storedVisitorId
    },
    
    async loadVisitorData() {
      if (!this.visitorId) return
      
      try {
        const response = await axios.get(`${API_BASE}/visitor/${this.visitorId}`)
        const data = response.data
        this.email = data.email
        this.actions = data.actions || []
      } catch (error) {
        console.error('Visitor verisi yüklenemedi:', error)
      }
    },
    
    async trackAction(actionType, metadata = {}) {
      if (!this.visitorId) {
        this.showStatus('Visitor ID bulunamadı. Sayfayı yenileyin.', 'error')
        return
      }
      
      // Backend bağlantısını kontrol et
      if (!this.backendConnected) {
        const connected = await this.checkBackendConnection()
        if (!connected) {
          this.showStatus('Backend bağlantısı yok. Lütfen backend\'in çalıştığından emin olun.', 'error')
          // Yine de local olarak kaydet
          const localAction = {
            type: actionType,
            timestamp: new Date().toISOString(),
            metadata: metadata
          }
          this.actions.push(localAction)
          return
        }
      }
      
      try {
        const response = await axios.post(
          `${API_BASE}/visitor/${this.visitorId}/action`,
          {
            action_type: actionType,
            metadata: metadata
          },
          {
            timeout: 10000
          }
        )
        
        if (response.data && response.data.success) {
          this.actions.push(response.data.action)
          
          let message = `${this.getActionName(actionType)} kaydedildi`
          if (response.data.engagement_error) {
            // HubSpot hatası varsa daha açıklayıcı mesaj göster
            if (response.data.engagement_error.includes('403') || response.data.engagement_error.includes('Forbidden')) {
              message = `${this.getActionName(actionType)} kaydedildi (Local) - HubSpot: API key geçersiz veya izinler yetersiz`
            } else if (response.data.engagement_error.includes('401') || response.data.engagement_error.includes('Unauthorized')) {
              message = `${this.getActionName(actionType)} kaydedildi (Local) - HubSpot: API key yanlış`
            } else {
              message = `${this.getActionName(actionType)} kaydedildi (Local) - HubSpot: ${response.data.engagement_error}`
            }
          }
          
          this.showStatus(message, response.data.engagement_error ? 'error' : 'success')
        } else {
          const errorMsg = response.data?.error || 'Bilinmeyen hata'
          this.showStatus(`Eylem kaydedilemedi: ${errorMsg}`, 'error')
        }
      } catch (error) {
        console.error('Eylem kaydedilemedi:', error)
        
        let errorMessage = 'Eylem kaydedilemedi'
        
        if (error.code === 'ECONNREFUSED' || error.message.includes('Network Error') || error.message.includes('Failed to fetch')) {
          this.backendConnected = false
          errorMessage = 'Backend bağlantı hatası. Backend çalışıyor mu? (http://localhost:5000)'
        } else if (error.response) {
          // Backend'den gelen hata mesajı
          errorMessage = error.response.data?.error || `Backend hatası: ${error.response.status}`
        } else if (error.message) {
          errorMessage = `Hata: ${error.message}`
        }
        
        // Yine de local olarak eylemi ekle (offline mod)
        const localAction = {
          type: actionType,
          timestamp: new Date().toISOString(),
          metadata: metadata
        }
        this.actions.push(localAction)
        this.showStatus(`${errorMessage} (Local olarak kaydedildi)`, 'error')
      }
    },
    
    async submitForm() {
      await this.trackAction('form_submit', {
        description: `Form gönderildi: ${this.formData.name} - ${this.formData.phone}`
      })
      this.formData = { name: '', phone: '' }
    },
    
    async sendEmail() {
      await this.trackAction('email_send', {
        description: `Email gönderildi: ${this.emailData.to} - ${this.emailData.message.substring(0, 50)}...`
      })
      this.emailData = { to: '', message: '' }
    },
    
    async trackButtonClick() {
      this.clickCount++
      await this.trackAction('button_click', {
        description: `Buton tıklandı (${this.clickCount}. kez)`
      })
    },
    
    async downloadReport() {
      if (!this.reportEmail) {
        this.showStatus('Lütfen email adresinizi girin', 'error')
        return
      }
      
      // Önce email'i visitor'a bağla
      if (!this.email) {
        try {
          const response = await axios.post(
            `${API_BASE}/visitor/${this.visitorId}/email`,
            { email: this.reportEmail }
          )
          
          if (response.data.success) {
            this.email = this.reportEmail
            this.showStatus('Email bağlandı ve tüm eylemler HubSpot\'a aktarıldı!', 'success')
          }
        } catch (error) {
          console.error('Email bağlama hatası:', error)
          this.showStatus('Email bağlanamadı', 'error')
          return
        }
      }
      
      // Report indirme eylemini kaydet
      await this.trackAction('report_download', {
        description: `Report indirildi: ${this.reportEmail}`
      })
      
      // Simüle edilmiş report indirme
      this.showStatus('Report indirildi! Tüm eylemleriniz HubSpot timeline\'ında görünecek.', 'success')
      this.reportEmail = ''
    },
    
    async renderPdfAndSendEmail() {
      if (!this.reportEmail) {
        this.showStatus('Lütfen email adresinizi girin', 'error')
        return
      }
      
      if (!this.visitorId) {
        this.showStatus('Visitor ID bulunamadı. Sayfayı yenileyin.', 'error')
        return
      }
      
      this.isProcessing = true
      
      try {
        // 1. Önce email'i visitor'a bağla
        if (!this.email) {
          try {
            const emailResponse = await axios.post(
              `${API_BASE}/visitor/${this.visitorId}/email`,
              { email: this.reportEmail }
            )
            
            if (emailResponse.data.success) {
              this.email = this.reportEmail
            }
          } catch (error) {
            console.error('Email bağlama hatası:', error)
          }
        }
        
        // 2. PDF Render et (tracking hook otomatik çalışır)
        const pdfResponse = await axios.post(
          `${API_BASE}/visitor/${this.visitorId}/pdf/render`,
          {
            title: this.pdfTitle || 'Visitor Report',
            content: this.pdfContent || `Report for visitor ${this.visitorId}\nGenerated at ${new Date().toLocaleString()}`
          },
          {
            responseType: 'blob',
            timeout: 30000
          }
        )
        
        // PDF'i blob olarak al ve base64'e çevir
        const pdfBlob = pdfResponse.data
        const reader = new FileReader()
        
        const pdfBase64 = await new Promise((resolve, reject) => {
          reader.onloadend = () => {
            const base64String = reader.result.split(',')[1]
            resolve(base64String)
          }
          reader.onerror = reject
          reader.readAsDataURL(pdfBlob)
        })
        
        // PDF'i indir (opsiyonel)
        const url = window.URL.createObjectURL(pdfBlob)
        const link = document.createElement('a')
        link.href = url
        link.download = `report_${this.visitorId}_${Date.now()}.pdf`
        document.body.appendChild(link)
        link.click()
        document.body.removeChild(link)
        window.URL.revokeObjectURL(url)
        
        // 3. Email gönder (tracking hook otomatik çalışır)
        const emailSendResponse = await axios.post(
          `${API_BASE}/visitor/${this.visitorId}/email/send`,
          {
            to: this.reportEmail,
            subject: this.pdfTitle || 'Visitor Report',
            body: `Merhaba,\n\nEkte ${this.pdfTitle || 'Visitor Report'} dosyasını bulabilirsiniz.\n\nVisitor ID: ${this.visitorId}\nOluşturulma Tarihi: ${new Date().toLocaleString()}`,
            pdf_data: pdfBase64
          },
          {
            timeout: 30000
          }
        )
        
        if (emailSendResponse.data.success) {
          // Action'ları güncelle
          await this.loadVisitorData()
          
          let message = 'PDF render edildi ve email gönderildi!'
          if (emailSendResponse.data.engagement_error) {
            if (emailSendResponse.data.engagement_error.includes('403') || emailSendResponse.data.engagement_error.includes('Forbidden')) {
              message += ' (Local kaydedildi - HubSpot: API key geçersiz veya izinler yetersiz)'
            } else {
              message += ` (Local kaydedildi - HubSpot: ${emailSendResponse.data.engagement_error})`
            }
            this.showStatus(message, 'error')
          } else {
            this.showStatus(message + ' Tüm eylemler HubSpot timeline\'ında görünecek.', 'success')
          }
        } else {
          this.showStatus('Email gönderilemedi', 'error')
        }
        
        // Formu temizle
        this.reportEmail = ''
        this.pdfTitle = 'Visitor Report'
        this.pdfContent = ''
        
      } catch (error) {
        console.error('PDF render ve email gönderme hatası:', error)
        
        let errorMessage = 'PDF render veya email gönderme başarısız'
        if (error.code === 'ECONNREFUSED' || error.message.includes('Network Error') || error.message.includes('Failed to fetch')) {
          this.backendConnected = false
          errorMessage = 'Backend bağlantı hatası. Backend çalışıyor mu? (http://localhost:5000)'
        } else if (error.response) {
          errorMessage = error.response.data?.error || `Backend hatası: ${error.response.status}`
        } else if (error.message) {
          errorMessage = `Hata: ${error.message}`
        }
        
        this.showStatus(errorMessage, 'error')
      } finally {
        this.isProcessing = false
      }
    },
    
    getActionName(type) {
      const names = {
        'form_submit': 'Form Doldurma',
        'email_send': 'Email Gönderme',
        'email_sent': 'Email Gönderildi',
        'pdf_render': 'PDF Render Edildi',
        'button_click': 'Buton Tıklama',
        'report_download': 'Report İndirme'
      }
      return names[type] || type
    },
    
    showStatus(message, type = 'success') {
      this.statusMessage = message
      this.statusType = type
      setTimeout(() => {
        this.statusMessage = ''
      }, 5000)
    },
    
    async resetAll() {
      // Onay iste
      if (!confirm('Tüm verileri sıfırlamak istediğinizden emin misiniz?\n\nBu işlem:\n- LocalStorage\'ı temizler\n- Tüm eylem geçmişini siler\n- Yeni bir visitor oluşturur')) {
        return
      }
      
      this.isProcessing = true
      
      try {
        // LocalStorage'ı temizle
        localStorage.removeItem('visitor_id')
        console.log('[RESET] LocalStorage temizlendi')
        
        // Tüm state'i sıfırla
        this.visitorId = null
        this.email = null
        this.formData = {
          name: '',
          phone: ''
        }
        this.emailData = {
          to: '',
          message: ''
        }
        this.reportEmail = ''
        this.pdfTitle = 'Visitor Report'
        this.pdfContent = ''
        this.clickCount = 0
        this.actions = []
        
        console.log('[RESET] Tüm state sıfırlandı')
        
        // Yeni visitor oluştur
        await this.initializeVisitor()
        await this.loadVisitorData()
        
        this.showStatus('Tüm veriler sıfırlandı ve yeni visitor oluşturuldu!', 'success')
        console.log('[RESET] Yeni visitor oluşturuldu:', this.visitorId)
      } catch (error) {
        console.error('[RESET] Sıfırlama hatası:', error)
        this.showStatus('Sıfırlama sırasında bir hata oluştu', 'error')
      } finally {
        this.isProcessing = false
      }
    }
  }
}
</script>

