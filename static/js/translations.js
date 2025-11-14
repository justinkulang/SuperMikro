/**
 * TranslationManager - Handles multi-language support
 * Supports English, Arabic, and French
 */

class TranslationManager {
    constructor() {
        this.currentLanguage = 'en';
        this.translations = {};
        this.fallbackLanguage = 'en';
        this.availableLanguages = ['en', 'ar', 'fr'];
        this.languageNames = {
            'en': 'English',
            'ar': 'العربية',
            'fr': 'Français'
        };
    }

    /**
     * Initialize the translation system
     */
    async init() {
        // Load saved language preference or detect browser language
        const savedLang = this.getSavedLanguage();
        const browserLang = this.detectBrowserLanguage();
        const initialLang = savedLang || browserLang || this.fallbackLanguage;
        
        await this.setLanguage(initialLang);
    }

    /**
     * Load translations for a specific language
     */
    async loadTranslations(language) {
        if (this.translations[language]) {
            return this.translations[language];
        }

        try {
            const response = await fetch(`/static/translations/${language}.json`);
            if (!response.ok) {
                throw new Error(`Failed to load ${language} translations`);
            }
            
            this.translations[language] = await response.json();
            console.log(`[i18n] Loaded ${language} translations`);
            return this.translations[language];
        } catch (error) {
            console.error(`[i18n] Error loading ${language} translations:`, error);
            
            // Try to load fallback language if not already trying
            if (language !== this.fallbackLanguage && !this.translations[this.fallbackLanguage]) {
                console.log(`[i18n] Loading fallback language: ${this.fallbackLanguage}`);
                await this.loadTranslations(this.fallbackLanguage);
            }
            
            throw error;
        }
    }

    /**
     * Translate a key with optional parameters
     * @param {string} key - Translation key (e.g., 'common.welcome')
     * @param {object} params - Parameters to substitute (e.g., {name: 'John'})
     */
    translate(key, params = {}) {
        // Get translation from current language
        let text = this.getNestedValue(this.translations[this.currentLanguage], key);
        
        // Fallback to English if not found
        if (!text && this.currentLanguage !== this.fallbackLanguage) {
            console.warn(`[i18n] Missing translation for key: ${key} in ${this.currentLanguage}`);
            text = this.getNestedValue(this.translations[this.fallbackLanguage], key);
        }
        
        // If still not found, return the key itself
        if (!text) {
            console.error(`[i18n] Translation not found: ${key}`);
            return `[${key}]`;
        }
        
        // Replace parameters
        return this.replaceParams(text, params);
    }

    /**
     * Get nested value from object using dot notation
     */
    getNestedValue(obj, key) {
        return key.split('.').reduce((o, k) => (o || {})[k], obj);
    }

    /**
     * Replace parameters in translation string
     */
    replaceParams(text, params) {
        return text.replace(/\{(\w+)\}/g, (match, key) => {
            return params[key] !== undefined ? params[key] : match;
        });
    }

    /**
     * Set current language and update UI
     */
    async setLanguage(language) {
        if (!this.availableLanguages.includes(language)) {
            console.warn(`[i18n] Language ${language} not supported, using ${this.fallbackLanguage}`);
            language = this.fallbackLanguage;
        }

        try {
            // Load translations if not already loaded
            if (!this.translations[language]) {
                await this.loadTranslations(language);
            }

            this.currentLanguage = language;
            this.saveLanguage(language);
            
            // Update HTML lang attribute
            document.documentElement.setAttribute('lang', language);
            
            // Apply RTL for Arabic
            if (language === 'ar') {
                document.documentElement.setAttribute('dir', 'rtl');
                document.body.classList.add('rtl-mode');
            } else {
                document.documentElement.setAttribute('dir', 'ltr');
                document.body.classList.remove('rtl-mode');
            }
            
            // Update all translatable elements
            this.updatePageTranslations();
            
            // Update language switcher
            this.updateLanguageSwitcher();
            
            console.log(`[i18n] Language set to: ${language}`);
            
            // Dispatch event for other components
            window.dispatchEvent(new CustomEvent('languageChanged', { 
                detail: { language, languageName: this.languageNames[language] }
            }));
            
        } catch (error) {
            console.error(`[i18n] Error setting language to ${language}:`, error);
        }
    }

    /**
     * Update all elements with data-i18n attribute
     */
    updatePageTranslations() {
        // Update elements with data-i18n attribute
        document.querySelectorAll('[data-i18n]').forEach(element => {
            const key = element.getAttribute('data-i18n');
            const params = element.getAttribute('data-i18n-params');
            const parsedParams = params ? JSON.parse(params) : {};
            
            const translation = this.translate(key, parsedParams);
            
            // Update text content or placeholder
            if (element.tagName === 'INPUT' || element.tagName === 'TEXTAREA') {
                if (element.hasAttribute('placeholder')) {
                    element.setAttribute('placeholder', translation);
                } else {
                    element.value = translation;
                }
            } else {
                element.textContent = translation;
            }
        });

        // Update elements with data-i18n-html attribute (for HTML content)
        document.querySelectorAll('[data-i18n-html]').forEach(element => {
            const key = element.getAttribute('data-i18n-html');
            const translation = this.translate(key);
            element.innerHTML = translation;
        });

        // Update title attribute
        document.querySelectorAll('[data-i18n-title]').forEach(element => {
            const key = element.getAttribute('data-i18n-title');
            const translation = this.translate(key);
            element.setAttribute('title', translation);
        });
    }

    /**
     * Get current language
     */
    getCurrentLanguage() {
        return this.currentLanguage;
    }

    /**
     * Get available languages
     */
    getAvailableLanguages() {
        return this.availableLanguages;
    }

    /**
     * Get language name
     */
    getLanguageName(language) {
        return this.languageNames[language] || language;
    }

    /**
     * Check if translation exists
     */
    hasTranslation(key) {
        return !!this.getNestedValue(this.translations[this.currentLanguage], key);
    }

    /**
     * Save language preference to localStorage
     */
    saveLanguage(language) {
        try {
            localStorage.setItem('supermikro_language', language);
            localStorage.setItem('supermikro_language_timestamp', Date.now().toString());
        } catch (error) {
            console.warn('[i18n] Could not save language preference:', error);
        }
    }

    /**
     * Get saved language from localStorage
     */
    getSavedLanguage() {
        try {
            return localStorage.getItem('supermikro_language');
        } catch (error) {
            console.warn('[i18n] Could not read language preference:', error);
            return null;
        }
    }

    /**
     * Detect browser language
     */
    detectBrowserLanguage() {
        const browserLang = navigator.language || navigator.userLanguage;
        const langCode = browserLang.split('-')[0]; // Get 'en' from 'en-US'
        
        if (this.availableLanguages.includes(langCode)) {
            return langCode;
        }
        
        return null;
    }

    /**
     * Update language switcher UI
     */
    updateLanguageSwitcher() {
        const currentLangElement = document.getElementById('currentLang');
        if (currentLangElement) {
            currentLangElement.textContent = this.languageNames[this.currentLanguage];
        }

        // Update active state in dropdown
        document.querySelectorAll('.lang-option').forEach(option => {
            const lang = option.getAttribute('data-lang');
            if (lang === this.currentLanguage) {
                option.classList.add('active');
            } else {
                option.classList.remove('active');
            }
        });
    }

    /**
     * Translate and show alert message
     */
    showTranslatedAlert(key, type = 'info', params = {}) {
        const message = this.translate(key, params);
        if (typeof showAlert === 'function') {
            showAlert('globalAlert', type, message);
        } else {
            console.log(`[${type}] ${message}`);
        }
    }
}

// Create global instance
window.i18n = new TranslationManager();

// Helper function for quick translation (with fallback)
window.t = function(key, params) {
    try {
        if (window.i18n && window.i18n.translate) {
            return window.i18n.translate(key, params);
        }
        return key;
    } catch (error) {
        console.warn('[i18n] Translation error:', error);
        return key;
    }
};

// Initialize on page load (non-blocking)
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initTranslations);
} else {
    // DOM already loaded
    setTimeout(initTranslations, 100);
}

async function initTranslations() {
    try {
        await window.i18n.init();
        console.log('[i18n] Translation system initialized');
    } catch (error) {
        console.error('[i18n] Failed to initialize translation system:', error);
        // Don't block the app if translations fail
    }
}
