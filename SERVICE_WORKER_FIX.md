# 🔧 Service Worker Timeout Fix

## Problem Identified:
The "You're Offline" message appears because the **Service Worker** was intercepting PDF generation requests and timing out after 30 seconds (browser default).

## Root Cause:
- Service Worker intercepts ALL requests including PDF generation
- PDF generation takes longer than 30 seconds for large batches
- Service Worker times out and shows offline page
- Backend timeout fix (300 seconds) doesn't help because Service Worker blocks it

## Solution:
**Bypass Service Worker for long-running operations**

### Changes Made to `sw.js`:

```javascript
// Skip service worker for PDF generation and export routes
if (url.pathname.includes('/export') || 
    url.pathname.includes('/pdf') || 
    url.pathname.includes('/download')) {
  console.log('[SW] Bypassing service worker for long-running request');
  event.respondWith(fetch(request));  // Direct fetch, no timeout
  return;
}
```

## How It Works:

### Before:
```
Browser → Service Worker (30s timeout) → Backend (300s timeout)
          ↓ TIMEOUT!
     Offline Page
```

### After:
```
Browser → Service Worker (detects PDF request)
          ↓ BYPASS
Browser → Backend directly (300s timeout) → Success!
```

## Testing:
1. Clear browser cache (Ctrl+Shift+Delete)
2. Reload page (Ctrl+F5)
3. Generate PDF
4. Should work without offline message

## Additional Notes:
- Service Worker version updated to v1.0.1
- Browser will auto-update service worker
- May need to close and reopen browser for full effect
