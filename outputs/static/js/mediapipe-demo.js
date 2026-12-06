/* Live hand landmark demo. Camera frames are processed in the browser. */
const video = document.querySelector('[data-sign-video]');
if (video) {
  const button = document.querySelector('[data-start-sign]');
  const captureButton = document.querySelector('[data-capture-gesture]');
  const switchButton = document.querySelector('[data-switch-camera]');
  const status = document.querySelector('[data-sign-status]');
  const canvas = document.querySelector('[data-landmark-canvas]');
  const canvasContext = canvas.getContext('2d');
  const emptyState = document.querySelector('[data-camera-empty]');
  const handCount = document.querySelector('[data-hand-count]');
  const detectedCard = document.querySelector('[data-detected]');
  const detectedLabel = document.querySelector('[data-detected-text]');
  const detectedDetail = document.querySelector('[data-detected-detail]');
  const form = document.querySelector('[data-sign-form]');
  let stream = null;
  let landmarker = null;
  let running = false;
  let lastVideoTime = -1;
  let currentGesture = null;
  let frameId = null;
  let facingMode = 'user';
  let lastInferenceAt = 0;
  const mobile = matchMedia('(max-width: 760px)').matches || navigator.userAgentData?.mobile === true;
  const inferenceInterval = mobile ? 85 : 35;

  const connections = [
    [0,1],[1,2],[2,3],[3,4], [0,5],[5,6],[6,7],[7,8], [5,9],[9,10],[10,11],[11,12],
    [9,13],[13,14],[14,15],[15,16], [13,17],[17,18],[18,19],[19,20], [0,17]
  ];

  function say(message) { status.textContent = message; }

  async function createLandmarker() {
    if (landmarker) return landmarker;
    say('Chargement du modèle MediaPipe… Une connexion Internet est nécessaire au premier lancement.');
    const vision = await import('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.3.0/vision_bundle.mjs');
    const files = await vision.FilesetResolver.forVisionTasks('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@1.3.0/wasm');
    const options = {
      baseOptions: {
        modelAssetPath: 'https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task',
        delegate: 'GPU'
      },
      runningMode: 'VIDEO', numHands: 2,
      minHandDetectionConfidence: 0.45, minHandPresenceConfidence: 0.45, minTrackingConfidence: 0.45
    };
    try { landmarker = await vision.HandLandmarker.createFromOptions(files, options); }
    catch (gpuError) {
      // Some demo laptops have no compatible WebGL/GPU delegate; CPU is the fallback.
      landmarker = await vision.HandLandmarker.createFromOptions(files, { ...options, baseOptions: { ...options.baseOptions, delegate: 'CPU' } });
    }
    return landmarker;
  }

  function classifyPose(points) {
    const distanceFromWrist = point => Math.hypot(point.x - points[0].x, point.y - points[0].y);
    // Compare finger length from the wrist instead of screen-up direction so
    // rotated hands still classify reasonably well on handheld cameras.
    const extended = [[8,6],[12,10],[16,14],[20,18]].map(([tip,pip]) => distanceFromWrist(points[tip]) > distanceFromWrist(points[pip]) * 1.13);
    const thumbUp = distanceFromWrist(points[4]) > distanceFromWrist(points[3]) * 1.12 && points[4].y < points[3].y;
    if (extended.every(Boolean)) return { label: 'Main ouverte', confidence: 0.91 };
    if (extended[0] && !extended[1] && !extended[2] && !extended[3]) return { label: 'Index pointé', confidence: 0.84 };
    if (thumbUp && extended.every(value => !value)) return { label: 'Pouce levé', confidence: 0.82 };
    if (extended.every(value => !value) && !thumbUp) return { label: 'Poing fermé', confidence: 0.86 };
    return { label: 'Geste détecté — à vérifier', confidence: 0.62 };
  }

  function paint(result) {
    const width = video.videoWidth;
    const height = video.videoHeight;
    if (!width || !height) return;
    if (canvas.width !== width || canvas.height !== height) { canvas.width = width; canvas.height = height; }
    canvasContext.clearRect(0, 0, width, height);
    // Mirror the landmarks to align them with the selfie preview.
    canvasContext.save();
    canvasContext.translate(width, 0);
    canvasContext.scale(-1, 1);
    for (const hand of result.landmarks) {
      canvasContext.lineWidth = Math.max(2, width / 420);
      canvasContext.strokeStyle = '#71f0cf';
      canvasContext.fillStyle = '#ffffff';
      for (const [from,to] of connections) {
        canvasContext.beginPath();
        canvasContext.moveTo(hand[from].x * width, hand[from].y * height);
        canvasContext.lineTo(hand[to].x * width, hand[to].y * height);
        canvasContext.stroke();
      }
      for (const point of hand) {
        canvasContext.beginPath();
        canvasContext.arc(point.x * width, point.y * height, Math.max(2.5, width / 190), 0, Math.PI * 2);
        canvasContext.fill(); canvasContext.stroke();
      }
    }
    canvasContext.restore();
  }

  function renderLoop() {
    if (!running) return;
    const now = performance.now();
    if (video.readyState >= 2 && video.currentTime !== lastVideoTime && now - lastInferenceAt >= inferenceInterval) {
      lastVideoTime = video.currentTime;
      lastInferenceAt = now;
      try {
        const result = landmarker.detectForVideo(video, performance.now());
        paint(result);
        const count = result.landmarks.length;
        handCount.hidden = false;
        handCount.textContent = `${count} ${count > 1 ? 'mains détectées' : 'main détectée'}`;
        currentGesture = count ? classifyPose(result.landmarks[0]) : null;
        captureButton.disabled = !currentGesture;
        if (!count) say('Je ne vois pas encore de main. Placez votre main entière dans le cadre, paume tournée vers la caméra.');
        else say(`${count} main${count > 1 ? 's' : ''} suivie${count > 1 ? 's' : ''} en direct · 21 points par main.`);
      } catch (error) {
        console.error('MediaPipe frame error', error);
        say('Le suivi a rencontré une erreur. Arrêtez puis relancez la caméra.');
        stopCamera(); return;
      }
    }
    frameId = requestAnimationFrame(renderLoop);
  }

  function stopCamera() {
    running = false;
    if (frameId !== null) cancelAnimationFrame(frameId);
    stream?.getTracks().forEach(track => track.stop());
    stream = null; video.srcObject = null; currentGesture = null;
    canvasContext.clearRect(0, 0, canvas.width, canvas.height);
    handCount.hidden = true; emptyState.hidden = false;
    button.textContent = 'Activer la caméra';
    switchButton.disabled = true;
    switchButton.textContent = 'Caméra avant';
    captureButton.disabled = true;
    say('Caméra arrêtée. Les images ne sont pas envoyées au serveur.');
  }

  button.addEventListener('click', async () => {
    if (running) { stopCamera(); return; }
    if (!navigator.mediaDevices?.getUserMedia) {
      say('Cette adresse ne permet pas l’accès caméra. Utilisez localhost ou ouvrez l’application en HTTPS.'); return;
    }
    button.disabled = true;
    button.textContent = 'Initialisation…';
    try {
      facingMode = 'user';
      stream = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: facingMode }, width: { ideal: mobile ? 640 : 960 }, height: { ideal: mobile ? 480 : 540 }, frameRate: { ideal: 18, max: 24 } } });
      video.srcObject = stream;
      await video.play();
      if (mobile) {
        const track = stream.getVideoTracks()[0];
        try {
          const modes = track.getCapabilities?.().focusMode;
          if (modes?.includes('continuous')) await track.applyConstraints({ advanced: [{ focusMode: 'continuous' }] });
        } catch { /* Device does not expose focus controls; keep the browser defaults. */ }
      }
      await createLandmarker();
      running = true; lastVideoTime = -1;
      emptyState.hidden = true;
      button.textContent = 'Arrêter la caméra';
      switchButton.disabled = false;
      switchButton.textContent = 'Caméra arrière';
      say('MediaPipe est prêt. Montrez une main entière à la caméra.');
      renderLoop();
    } catch (error) {
      console.error('Camera / MediaPipe initialization failed', error);
      stream?.getTracks().forEach(track => track.stop()); stream = null; video.srcObject = null;
      emptyState.hidden = false; button.textContent = 'Réessayer';
      say(error?.name === 'NotAllowedError'
        ? 'Autorisation caméra refusée. Autorisez la caméra dans les réglages du navigateur puis réessayez.'
        : 'Impossible de charger MediaPipe ou la caméra. Vérifiez la connexion Internet et réessayez.');
    } finally { button.disabled = false; }
  });

  switchButton.addEventListener('click', async () => {
    if (!running) return;
    const nextFacing = facingMode === 'user' ? 'environment' : 'user';
    stream?.getTracks().forEach(track => track.stop());
    running = false;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: false, video: { facingMode: { ideal: nextFacing }, width: { ideal: mobile ? 640 : 960 }, height: { ideal: mobile ? 480 : 540 }, frameRate: { ideal: 18, max: 24 } } });
      video.srcObject = stream;
      await video.play();
      facingMode = nextFacing;
      lastVideoTime = -1;
      running = true;
      switchButton.textContent = facingMode === 'user' ? 'Caméra arrière' : 'Caméra avant';
      say('Caméra changée. Replacez la main entière au centre du cadre.');
      renderLoop();
    } catch {
      say('Cette caméra ne peut pas être activée. Réessayez avec l’autre caméra.');
      stopCamera();
    }
  });

  captureButton.addEventListener('click', () => {
    if (!currentGesture) return;
    detectedLabel.textContent = currentGesture.label;
    detectedDetail.textContent = `Suivi de ${handCount.textContent} par MediaPipe · estimation de forme ${Math.round(currentGesture.confidence * 100)} % · geste générique, pas une traduction en langue des signes.`;
    detectedCard.hidden = false;
  });

  document.querySelector('[data-confirm-sign]').addEventListener('click', () => {
    if (!detectedLabel.textContent.trim()) return;
    form.querySelector('[name="content"]').value = `Geste de démonstration détecté : ${detectedLabel.textContent}`;
    form.requestSubmit();
  });

  document.querySelector('[data-correct-sign]').addEventListener('click', () => {
    const correction = window.prompt('Modifiez le libellé de démonstration :', detectedLabel.textContent);
    if (correction?.trim()) detectedLabel.textContent = correction.trim();
  });

  window.addEventListener('pagehide', () => {
    stopCamera();
    landmarker?.close();
  }, { once: true });
}
