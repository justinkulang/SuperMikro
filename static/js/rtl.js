/**
 * RTLManager - Handles Right-to-Left layout for Arabic
 */

class RTLManager {
    constructor() {
        this.isRTL = false;
    }

    /**
     * Apply RTL layout
     */
    applyRTL() {
        if (this.isRTL) return;
        
        console.log('[RTL] Applying RTL layout');
        
        // Set direction
        document.documentElement.setAttribute('dir', 'rtl');
        document.body.classList.add('rtl-mode');
        
        // Flip layout
        this.flipLayout();
        
        this.isRTL = true;
    }

    /**
     * Remove RTL and restore LTR
     */
    removeRTL() {
        if (!this.isRTL) return;
        
        console.log('[RTL] Removing RTL layout');
        
        // Set direction
        document.documentElement.setAttribute('dir', 'ltr');
        document.body.classList.remove('rtl-mode');
        
        // Restore layout
        this.restoreLayout();
        
        this.isRTL = false;
    }

    /**
     * Flip UI elements for RTL
     */
    flipLayout() {
        // Add RTL-specific classes or styles if needed
        // Most flipping is handled by CSS with [dir="rtl"] selector
    }

    /**
     * Restore LTR layout
     */
    restoreLayout() {
        // Remove RTL-specific classes or styles if needed
    }

    /**
     * Check if currently in RTL mode
     */
    isRTLMode() {
        return this.isRTL;
    }
}

// Create global instance
window.rtlManager = new RTLManager();

// Listen for language changes
window.addEventListener('languageChanged', (event) => {
    const { language } = event.detail;
    
    if (language === 'ar') {
        window.rtlManager.applyRTL();
    } else {
        window.rtlManager.removeRTL();
    }
});
