/* QR scanner with jsQR fallback so phones without BarcodeDetector can scan. */
(() => {
  const button = document.querySelector('[data-scan-button]');
  if (!button) return;
  const panel = document.querySelector('[data-scan-panel]');
  const video = document.querySelector('[data-qr-video]');
  const status = document.querySelector('[data-qr-status]');
  const stopButton = document.querySelector('[data-stop-camera]');
  const codeInput = document.querySelector('[name="session_code"]');
  const joinForm = codeInput?.form;
  const canvas = document.createElement('canvas');
  const context = canvas.getContext('2d', { willReadFrequently: true });
  let stream = null;
  let running = false;
  let frameId = null;
  let lastScanAt = 0;

  function extractCode(value) {
    const text = value.trim();
    if (/^[a-z0-9]{6}$/i.test(text)) return text.toUpperCase();
    const match = text.match(/(?:patient\/consultation\/|session_code=|session=|code=)([a-z0-9]{6})(?:[/?&#]|$)/i);
    return match?.[1]?.toUpperCase() || null;
  }

  function stopScanner(hidePanel = false) {
    running = false;
    if (frameId !== null) cancelAnimationFrame(frameId);
    stream?.getTracks().forEach(track => track.stop());
    stream = null;
    video.srcObject = null;
    button.textContent = 'Scanner un QR code';
    if (hidePanel) panel.hidden = true;
  }

  async function inspectFrame() {
    if (!running) return;
    if (video.readyState >= 2 && video.videoWidth > 0 && performance.now() - lastScanAt > 160) {
      lastScanAt = performance.now();
      const scale = Math.min(1, 720 / video.videoWidth);
      canvas.width = Math.round(video.videoWidth * scale);
      canvas.height = Math.round(video.videoHeight * scale);
      context.drawImage(video, 0, 0, canvas.width, canvas.height);
      if (typeof window.jsQR !== 'function') {
        status.textContent = 'Le lecteur QR n’a pas pu charger. Vérifiez votre connexion ou saisissez le code ci-dessus.';
        stopScanner(); return;
      }
      const pixels = context.getImageData(0, 0, canvas.width, canvas.height);
      const qr = window.jsQR(pixels.data, pixels.width, pixels.height, { inversionAttempts: 'attemptBoth' });
      if (qr) {
        const code = extractCode(qr.data);
        if (!code) status.textContent = 'QR détecté, mais il ne contient pas de code de consultation e-resak@ à 6 caractères.';
        else {
          stopScanner();
          codeInput.value = code;
          status.textContent = `Code ${code} lu. Ouverture de la consultation…`;
          joinForm.requestSubmit();
          return;
        }
      }
    }
    frameId = requestAnimationFrame(inspectFrame);
  }

  button.addEventListener('click', async () => {
    if (running) { stopScanner(true); return; }
    panel.hidden = false;
    if (!navigator.mediaDevices?.getUserMedia) {
      status.textContent = 'La caméra nécessite HTTPS ou localhost. Ouvrez l’adresse HTTPS du tunnel sur votre téléphone.';
      return;
    }
    button.disabled = true;
    status.textContent = 'Demande d’autorisation caméra…';
    try {
      stream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 } }
      });
      video.srcObject = stream;
      await video.play();
      running = true;
      button.textContent = 'Fermer le scanner';
      status.textContent = 'Placez le QR dans le cadre et maintenez le téléphone stable.';
      inspectFrame();
    } catch (error) {
      stream?.getTracks().forEach(track => track.stop()); stream = null;
      status.textContent = error?.name === 'NotAllowedError'
        ? 'Accès caméra refusé. Autorisez la caméra dans les réglages du navigateur puis réessayez.'
        : 'Impossible d’ouvrir la caméra. Vérifiez les autorisations et réessayez.';
    } finally { button.disabled = false; }
  });

  stopButton.addEventListener('click', () => stopScanner(true));
  window.addEventListener('pagehide', () => stopScanner(true), { once: true });
})();
