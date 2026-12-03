// Keep Instagram off the page until the visitor opens the reel; closing stops playback.
(() => {
  const panel = document.getElementById('beach-set');
  const slot = panel.querySelector('[data-reel-player]');
  let frame;
  function sync() {
    if (panel.open && !frame) {
      frame = slot.querySelector('template').content.firstElementChild.cloneNode(true);
      slot.append(frame);
    } else if (!panel.open && frame) {
      frame.remove();
      frame = null;
    }
  }
  panel.addEventListener('toggle', sync);
  window.addEventListener('message', event => {
    if (event.origin !== 'https://www.instagram.com' || !frame || event.source !== frame.contentWindow) return;
    let data = event.data;
    try { if (typeof data === 'string') data = JSON.parse(data); } catch { return; }
    if (data?.type !== 'MEASURE') return;
    const height = Number(data.details?.height);
    if (Number.isFinite(height) && height >= 180 && height <= 1400) frame.style.height = Math.ceil(height) + 'px';
  });
  sync();
})();
