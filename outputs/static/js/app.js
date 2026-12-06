/* Small progressive enhancements; the consultation remains usable without JavaScript. */
(() => {
  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

  const storedLanguage = localStorage.getItem('eresaka-language') || 'fr';
  const applyLanguage = language => {
    const selected = language === 'mg' ? 'mg' : 'fr';
    document.documentElement.lang = selected;
    const strings = window.ERESAKA_TRANSLATIONS?.[selected] || {};
    $$('[data-i18n]').forEach(node => { if (strings[node.dataset.i18n]) node.textContent = strings[node.dataset.i18n]; });
    $$('[data-i18n-placeholder]').forEach(node => { if (strings[node.dataset.i18nPlaceholder]) node.placeholder = strings[node.dataset.i18nPlaceholder]; });
    $$('[data-setting="language"]').forEach(select => { select.value = selected; });
  };
  applyLanguage(storedLanguage);
  document.addEventListener('change', event => {
    if (event.target.matches('[data-setting="language"]')) {
      localStorage.setItem('eresaka-language', event.target.value);
      applyLanguage(event.target.value);
    }
  });

  $$('[data-tab]').forEach(tab => tab.addEventListener('click', () => {
    const group = tab.closest('.consultation-shell');
    $$('[data-tab]', group).forEach(item => { item.classList.toggle('is-active', item === tab); item.setAttribute('aria-selected', item === tab ? 'true' : 'false'); });
    $$('[role="tabpanel"]', group).forEach(panel => { panel.hidden = panel.id !== tab.dataset.tab; });
  }));

  $$('[data-phrase]').forEach(button => button.addEventListener('click', () => {
    const field = $(button.dataset.fill || '#patient-message');
    if (field) { field.value = button.dataset.phrase; field.focus(); }
  }));

  $$('[data-speak]').forEach(button => button.addEventListener('click', () => {
    if (!('speechSynthesis' in window)) return;
    window.speechSynthesis.cancel();
    const utterance = new SpeechSynthesisUtterance(button.dataset.speak);
    utterance.lang = document.documentElement.lang === 'mg' ? 'mg-MG' : 'fr-FR';
    window.speechSynthesis.speak(utterance);
  }));

  $$('[data-confirm]').forEach(form => form.addEventListener('submit', event => {
    if (!window.confirm(form.dataset.confirm)) event.preventDefault();
  }));

  $$('[data-qr-value]').forEach(container => {
    const canvas = $('canvas', container);
    const fallback = $('small', container);
    if (!window.QRCode?.toCanvas) {
      fallback.textContent = 'QR non chargé. Code patient : ' + container.dataset.qrValue;
      return;
    }
    window.QRCode.toCanvas(canvas, container.dataset.qrValue, { width: 176, margin: 2, errorCorrectionLevel: 'M' }, error => {
      if (error) fallback.textContent = 'QR indisponible. Code patient : ' + container.dataset.qrValue;
    });
  });
  $('[data-interpreter]')?.addEventListener('click', () => {
    if (window.confirm('Demander l’intervention d’un interprète humain ?')) $('[data-interpreter-form]')?.requestSubmit();
  });

  let activeSpeechRecognition = null;
  $('[data-listen]')?.addEventListener('click', event => {
    const button = event.currentTarget;
    const status = $('[data-speech-status]');
    const textarea = $('#professional-message');
    if (activeSpeechRecognition) {
      status.textContent = 'Fin de la transcription…';
      activeSpeechRecognition.stop();
      return;
    }
    const ChromeRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!ChromeRecognition) {
      status.textContent = 'La transcription vocale native de Chrome est indisponible dans ce navigateur. Vous pouvez saisir votre réponse au clavier.';
      return;
    }
    const recognition = new ChromeRecognition();
    const language = $('[data-consultation]')?.dataset.speechLang;
    const existingText = textarea.value.trim();
    let finalTranscript = '';
    let failureMessage = '';
    recognition.lang = language === 'mg' ? 'mg-MG' : 'fr-FR';
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.onstart = () => {
      activeSpeechRecognition = recognition;
      button.textContent = 'Arrêter la transcription';
      button.setAttribute('aria-pressed', 'true');
      status.textContent = 'Chrome écoute. Les mots apparaîtront ici au fur et à mesure…';
    };
    recognition.onresult = resultEvent => {
      let interimTranscript = '';
      for (let index = resultEvent.resultIndex; index < resultEvent.results.length; index += 1) {
        const result = resultEvent.results[index];
        if (result.isFinal) finalTranscript += result[0].transcript.trim() + ' ';
        else interimTranscript += result[0].transcript;
      }
      textarea.value = [existingText, finalTranscript.trim(), interimTranscript.trim()].filter(Boolean).join(' ').slice(0, 2000);
      status.textContent = interimTranscript ? `Transcription en cours : ${interimTranscript}` : 'Texte transcrit. Vous pouvez le corriger avant l’envoi.';
    };
    recognition.onerror = errorEvent => {
      failureMessage = errorEvent.error === 'not-allowed' || errorEvent.error === 'service-not-allowed'
        ? 'Chrome n’a pas accès au microphone. Autorisez-le dans les réglages du site.'
        : errorEvent.error === 'network'
          ? 'Le service de reconnaissance de Chrome ne répond pas. Vérifiez la connexion Internet.'
          : errorEvent.error === 'no-speech'
            ? 'Aucune parole détectée. Rapprochez-vous du microphone puis recommencez.'
            : 'La transcription s’est interrompue. Relancez-la ou saisissez le texte.';
      status.textContent = failureMessage;
    };
    recognition.onend = () => {
      if (activeSpeechRecognition === recognition) activeSpeechRecognition = null;
      button.textContent = 'Démarrer la transcription';
      button.setAttribute('aria-pressed', 'false');
      if (!failureMessage) status.textContent = 'Transcription terminée. Relisez le texte puis envoyez votre réponse.';
    };
    activeSpeechRecognition = recognition;
    try { recognition.start(); }
    catch {
      activeSpeechRecognition = null;
      status.textContent = 'Chrome n’a pas pu démarrer la transcription. Vérifiez l’autorisation du microphone.';
    }
  });

  $$('[data-setting]').forEach(control => {
    const key = `eresaka-${control.dataset.setting}`;
    const saved = localStorage.getItem(key);
    if (saved !== null) { if (control.type === 'checkbox') control.checked = saved === 'true'; else control.value = saved; }
    const apply = () => {
      localStorage.setItem(key, control.type === 'checkbox' ? control.checked : control.value);
      if (control.dataset.setting === 'contrast') document.body.classList.toggle('high-contrast', control.checked);
      if (control.dataset.setting === 'textSize') document.documentElement.dataset.textSize = control.value;
    };
    control.addEventListener('change', apply); apply();
  });
  const contrast = localStorage.getItem('eresaka-contrast'); if (contrast === 'true') document.body.classList.add('high-contrast');
  const savedSize = localStorage.getItem('eresaka-textSize'); if (savedSize) document.documentElement.dataset.textSize = savedSize;
})();
