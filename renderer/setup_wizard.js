export function initQuickSetup(onComplete) {
  const backdrop = document.getElementById('quick-setup-backdrop');
  if (!backdrop) {
    onComplete();
    return;
  }

  // If already setup, just complete
  if (window.electronAPI && window.electronAPI.store) {
    if (window.electronAPI.store.get('setup_completed')) {
      onComplete();
      return;
    }
  } else if (window.localStorage.getItem('setup_completed')) {
    onComplete();
    return;
  }

  // Show Wizard
  backdrop.classList.remove('hidden');

  let currentStep = 1;
  const totalSteps = 5;

  const btnNext = document.getElementById('setup-next-btn');
  const btnBack = document.getElementById('setup-back-btn');
  const title = document.getElementById('setup-step-title');
  const subtitle = document.getElementById('setup-step-subtitle');

  const titles = [
    'Welcome to MEIKO',
    'Google Gemini AI',
    'Web Search (Serper)',
    'Real-time Weather',
    'Ready to Go'
  ];

  const safeStorageSet = (key, val) => {
    if (window.electronAPI && window.electronAPI.safeStore) {
      window.electronAPI.safeStore.set(key, val);
    } else if (window.localStorage) {
      window.localStorage.setItem(key, val);
    }
  };

  const showStep = (step) => {
    for (let i = 1; i <= totalSteps; i++) {
      const el = document.getElementById(`setup-step-${i}`);
      if (el) {
        if (i === step) el.classList.remove('hidden');
        else el.classList.add('hidden');
      }
    }
    title.innerText = titles[step - 1];
    
    if (step === 1) {
      btnBack.classList.add('hidden');
      btnNext.innerText = 'Next';
    } else if (step === totalSteps) {
      btnBack.classList.remove('hidden');
      btnNext.innerText = 'Finish Setup';
      prepareReview();
    } else {
      btnBack.classList.remove('hidden');
      btnNext.innerText = 'Next';
    }
  };

  const prepareReview = () => {
    const geminiKey = document.getElementById('setup-gemini-key').value;
    const serperKey = document.getElementById('setup-serper-key').value;
    const weatherKey = document.getElementById('setup-weather-key').value;
    
    const setStatus = (id, hasKey) => {
      const el = document.getElementById(id);
      if (hasKey) {
        el.innerText = '✓ Connected';
        el.style.color = 'var(--status-success)';
      } else {
        el.innerText = '○ Not configured';
        el.style.color = 'var(--text-dim)';
      }
    };
    
    setStatus('review-gemini-status', !!geminiKey);
    setStatus('review-serper-status', !!serperKey);
    setStatus('review-weather-status', !!weatherKey);
  };

  btnNext.addEventListener('click', () => {
    if (currentStep === 2) {
      const geminiKey = document.getElementById('setup-gemini-key').value.trim();
      if (!geminiKey) {
        const status = document.getElementById('setup-gemini-status');
        status.innerText = 'Gemini API Key is required to continue.';
        status.style.color = 'var(--status-error)';
        return;
      }
    }

    if (currentStep < totalSteps) {
      currentStep++;
      showStep(currentStep);
    } else {
      // Finish
      saveConfigurations().then(() => {
        backdrop.classList.add('hidden');
        onComplete();
      });
    }
  });

  btnBack.addEventListener('click', () => {
    if (currentStep > 1) {
      currentStep--;
      showStep(currentStep);
    }
  });

  // Skip buttons
  document.getElementById('setup-skip-serper-btn')?.addEventListener('click', () => {
    currentStep++;
    showStep(currentStep);
  });
  document.getElementById('setup-skip-weather-btn')?.addEventListener('click', () => {
    currentStep++;
    showStep(currentStep);
  });

  // Help buttons
  const setupHelpToggle = (btnId, boxId) => {
    document.getElementById(btnId)?.addEventListener('click', () => {
      document.getElementById(boxId).classList.toggle('hidden');
    });
  };
  setupHelpToggle('setup-help-gemini-btn', 'setup-help-gemini-box');
  setupHelpToggle('setup-help-serper-btn', 'setup-help-serper-box');
  setupHelpToggle('setup-help-weather-btn', 'setup-help-weather-box');

  async function saveConfigurations() {
    const geminiKey = document.getElementById('setup-gemini-key').value.trim();
    const serperKey = document.getElementById('setup-serper-key').value.trim();
    const weatherKey = document.getElementById('setup-weather-key').value.trim();
    
    // Save to Secure Storage
    safeStorageSet('gemini_api_key', geminiKey);
    safeStorageSet('serper_api_key', serperKey);
    safeStorageSet('open_weather_api_key', weatherKey);
    
    // Mark complete
    if (window.electronAPI && window.electronAPI.store) {
      window.electronAPI.store.set('setup_completed', true);
    } else {
      window.localStorage.setItem('setup_completed', 'true');
    }

    // Send to backend via REST so it takes effect immediately without restart
    try {
      const BACKEND_URL = 'http://127.0.0.1:8000';
      await fetch(`${BACKEND_URL}/settings/update`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          gemini_api_key: geminiKey,
          serper_api_key: serperKey,
          open_weather_api_key: weatherKey
        })
      });
    } catch (e) {
      console.warn('Failed to update backend on setup finish:', e);
    }
  }

  showStep(1);
}
