/**
 * Script de tracking et d'analytics pour No Code AI School
 * Suivi en temps réel des performances marketing
 */

class AnalyticsTracker {
  constructor(config = {}) {
    this.config = {
      apiEndpoint: config.apiEndpoint || '/api/analytics',
      trackingId: config.trackingId || 'NCAIS-001',
      enableRealTime: config.enableRealTime !== false,
      updateInterval: config.updateInterval || 5000,
      ...config
    }
    
    this.sessionData = {
      sessionId: this.generateSessionId(),
      startTime: Date.now(),
      pageViews: [],
      events: [],
      conversions: []
    }
    
    this.init()
  }

  init() {
    // Initialiser le tracking
    this.trackPageView()
    this.setupEventListeners()
    
    if (this.config.enableRealTime) {
      this.startRealTimeTracking()
    }
    
    // Intégration Google Analytics
    this.initGoogleAnalytics()
    
    // Intégration Facebook Pixel
    this.initFacebookPixel()
    
    console.log('Analytics Tracker initialisé pour No Code AI School')
  }

  generateSessionId() {
    return 'session_' + Date.now() + '_' + Math.random().toString(36).substr(2, 9)
  }

  trackPageView(page = window.location.pathname) {
    const pageView = {
      page,
      timestamp: Date.now(),
      referrer: document.referrer,
      userAgent: navigator.userAgent,
      sessionId: this.sessionData.sessionId
    }
    
    this.sessionData.pageViews.push(pageView)
    this.sendData('pageview', pageView)
    
    // Google Analytics
    if (typeof gtag !== 'undefined') {
      gtag('config', 'GA_MEASUREMENT_ID', {
        page_title: document.title,
        page_location: window.location.href
      })
    }
  }

  trackEvent(eventName, properties = {}) {
    const event = {
      name: eventName,
      properties: {
        ...properties,
        timestamp: Date.now(),
        sessionId: this.sessionData.sessionId,
        page: window.location.pathname
      }
    }
    
    this.sessionData.events.push(event)
    this.sendData('event', event)
    
    // Google Analytics
    if (typeof gtag !== 'undefined') {
      gtag('event', eventName, properties)
    }
    
    // Facebook Pixel
    if (typeof fbq !== 'undefined') {
      fbq('track', eventName, properties)
    }
  }

  trackConversion(type, value = 0, currency = 'EUR') {
    const conversion = {
      type,
      value,
      currency,
      timestamp: Date.now(),
      sessionId: this.sessionData.sessionId,
      page: window.location.pathname
    }
    
    this.sessionData.conversions.push(conversion)
    this.sendData('conversion', conversion)
    
    // Google Analytics Enhanced Ecommerce
    if (typeof gtag !== 'undefined') {
      gtag('event', 'purchase', {
        transaction_id: this.generateSessionId(),
        value: value,
        currency: currency,
        items: [{
          item_id: type,
          item_name: `No Code AI School - ${type}`,
          category: 'Formation',
          quantity: 1,
          price: value
        }]
      })
    }
    
    // Facebook Pixel Purchase
    if (typeof fbq !== 'undefined') {
      fbq('track', 'Purchase', {
        value: value,
        currency: currency,
        content_type: 'product',
        content_ids: [type]
      })
    }
  }

  setupEventListeners() {
    // Tracking des clics sur les CTA
    document.addEventListener('click', (e) => {
      const target = e.target.closest('button, a')
      if (!target) return
      
      const text = target.textContent.trim()
      const href = target.href
      
      // CTA principaux
      if (text.includes('CANDIDATURE') || text.includes('COMMENCER')) {
        this.trackEvent('cta_click', {
          cta_text: text,
          cta_type: 'primary',
          position: this.getElementPosition(target)
        })
      }
      
      // Liens externes
      if (href && !href.includes(window.location.hostname)) {
        this.trackEvent('external_link_click', {
          url: href,
          text: text
        })
      }
    })
    
    // Tracking du scroll
    let maxScroll = 0
    window.addEventListener('scroll', () => {
      const scrollPercent = Math.round((window.scrollY / (document.body.scrollHeight - window.innerHeight)) * 100)
      if (scrollPercent > maxScroll) {
        maxScroll = scrollPercent
        
        // Milestones de scroll
        if ([25, 50, 75, 90].includes(scrollPercent)) {
          this.trackEvent('scroll_milestone', {
            percentage: scrollPercent
          })
        }
      }
    })
    
    // Tracking du temps passé
    let timeOnPage = 0
    setInterval(() => {
      timeOnPage += 10
      
      // Milestones de temps
      if ([30, 60, 120, 300].includes(timeOnPage)) {
        this.trackEvent('time_milestone', {
          seconds: timeOnPage
        })
      }
    }, 10000)
    
    // Tracking de la sortie de page
    window.addEventListener('beforeunload', () => {
      this.trackEvent('page_exit', {
        time_on_page: Date.now() - this.sessionData.startTime,
        max_scroll: maxScroll
      })
    })
  }

  getElementPosition(element) {
    const rect = element.getBoundingClientRect()
    return {
      x: rect.left,
      y: rect.top,
      section: this.getCurrentSection(rect.top)
    }
  }

  getCurrentSection(y) {
    // Déterminer la section actuelle basée sur la position Y
    if (y < 800) return 'hero'
    if (y < 1600) return 'problems'
    if (y < 2400) return 'benefits'
    if (y < 3200) return 'testimonials'
    if (y < 4000) return 'pricing'
    return 'footer'
  }

  startRealTimeTracking() {
    setInterval(() => {
      this.sendRealTimeData()
    }, this.config.updateInterval)
  }

  sendRealTimeData() {
    const realTimeData = {
      sessionId: this.sessionData.sessionId,
      currentPage: window.location.pathname,
      timestamp: Date.now(),
      isActive: document.hasFocus(),
      scrollPosition: window.scrollY,
      viewportSize: {
        width: window.innerWidth,
        height: window.innerHeight
      }
    }
    
    this.sendData('realtime', realTimeData)
  }

  sendData(type, data) {
    // Envoi vers l'API backend
    if (this.config.apiEndpoint) {
      fetch(this.config.apiEndpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          type,
          data,
          trackingId: this.config.trackingId,
          timestamp: Date.now()
        })
      }).catch(error => {
        console.warn('Erreur envoi analytics:', error)
      })
    }
    
    // Stockage local pour backup
    const storageKey = `analytics_${type}_${Date.now()}`
    localStorage.setItem(storageKey, JSON.stringify({ type, data }))
    
    // Nettoyage du stockage local (garder seulement les 100 derniers)
    this.cleanupLocalStorage()
  }

  cleanupLocalStorage() {
    const keys = Object.keys(localStorage).filter(key => key.startsWith('analytics_'))
    if (keys.length > 100) {
      keys.sort().slice(0, keys.length - 100).forEach(key => {
        localStorage.removeItem(key)
      })
    }
  }

  initGoogleAnalytics() {
    // Chargement de Google Analytics 4
    const script = document.createElement('script')
    script.async = true
    script.src = 'https://www.googletagmanager.com/gtag/js?id=GA_MEASUREMENT_ID'
    document.head.appendChild(script)
    
    window.dataLayer = window.dataLayer || []
    function gtag(){dataLayer.push(arguments)}
    window.gtag = gtag
    gtag('js', new Date())
    gtag('config', 'GA_MEASUREMENT_ID', {
      send_page_view: false // On gère manuellement
    })
  }

  initFacebookPixel() {
    // Chargement du Facebook Pixel
    !function(f,b,e,v,n,t,s)
    {if(f.fbq)return;n=f.fbq=function(){n.callMethod?
    n.callMethod.apply(n,arguments):n.queue.push(arguments)};
    if(!f._fbq)f._fbq=n;n.push=n;n.loaded=!0;n.version='2.0';
    n.queue=[];t=b.createElement(e);t.async=!0;
    t.src=v;s=b.getElementsByTagName(e)[0];
    s.parentNode.insertBefore(t,s)}(window, document,'script',
    'https://connect.facebook.net/en_US/fbevents.js');
    
    fbq('init', 'FACEBOOK_PIXEL_ID')
    fbq('track', 'PageView')
  }

  // Méthodes publiques pour tracking manuel
  trackFormSubmission(formName, formData = {}) {
    this.trackEvent('form_submission', {
      form_name: formName,
      ...formData
    })
  }

  trackVideoPlay(videoName, duration = 0) {
    this.trackEvent('video_play', {
      video_name: videoName,
      duration: duration
    })
  }

  trackDownload(fileName, fileType) {
    this.trackEvent('file_download', {
      file_name: fileName,
      file_type: fileType
    })
  }

  // Méthodes de conversion spécifiques
  trackLeadGeneration(leadType, leadValue = 0) {
    this.trackConversion('lead_generation', leadValue)
    this.trackEvent('lead_generated', {
      lead_type: leadType,
      lead_value: leadValue
    })
  }

  trackPurchase(product, amount, currency = 'EUR') {
    this.trackConversion('purchase', amount, currency)
    this.trackEvent('purchase_completed', {
      product: product,
      amount: amount,
      currency: currency
    })
  }

  // Méthode pour obtenir les données de session
  getSessionData() {
    return {
      ...this.sessionData,
      duration: Date.now() - this.sessionData.startTime
    }
  }
}

// Initialisation automatique
document.addEventListener('DOMContentLoaded', () => {
  window.analyticsTracker = new AnalyticsTracker({
    trackingId: 'NCAIS-CNAIS-001',
    enableRealTime: true,
    updateInterval: 5000
  })
})

// Export pour utilisation en module
if (typeof module !== 'undefined' && module.exports) {
  module.exports = AnalyticsTracker
}
