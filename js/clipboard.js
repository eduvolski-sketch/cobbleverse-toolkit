(function(root) {
  'use strict';
  async function copy(text, nav, doc) {
    try { if(nav.clipboard && nav.clipboard.writeText) { await nav.clipboard.writeText(text); return 'clipboard'; } } catch { /* file:// ou permissão negada: tentar seleção local */ }
    const previous = doc.activeElement, area = doc.createElement('textarea');
    area.value = text; area.setAttribute('aria-label','Comando para copiar');
    area.style.cssText = 'position:fixed;left:0;top:0;opacity:0';
    doc.body.appendChild(area); area.focus(); area.select();
    let ok = false;
    try { ok = doc.execCommand('copy'); } catch { /* cópia manual na interface */ }
    finally { area.remove(); if(previous && previous.focus) previous.focus(); }
    return ok ? 'fallback' : 'manual';
  }
  root.CobbleClipboard = {copy};
  if(typeof module !== 'undefined' && module.exports) module.exports = {copy};
})(globalThis);
