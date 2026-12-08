import { initCsvUpload } from './csv-upload.js';
import { initSensorAccess, collectSensorWindow } from './sensor.js';
import { createRecorderController } from './recorder.js';
import { renderResultState, renderProcessingState } from './results.js';

function initMobileNav() {
  const toggleBtn = document.getElementById('nav-toggle');
  const drawer = document.getElementById('nav-mobile-drawer');
  if (!toggleBtn || !drawer) return;

  toggleBtn.addEventListener('click', () => {
    const isExpanded = toggleBtn.getAttribute('aria-expanded') === 'true';
    toggleBtn.setAttribute('aria-expanded', String(!isExpanded));
    drawer.classList.toggle('hidden', isExpanded);
  });
}

document.addEventListener('DOMContentLoaded', () => {
  initMobileNav();
  initPredictionPage();
});

function initPredictionPage() {
  const pageEl = document.querySelector('[data-page="prediction"]');
  if (!pageEl) return;

  const permissionBtn = document.getElementById('request-sensor-btn');
  const startBtn = document.getElementById('start-record-btn');
  const exampleBtn = document.getElementById('run-example-btn');
  const retryBtn = document.getElementById('retry-record-btn');
  const statusBanner = document.getElementById('sensor-status-banner');
  const phaseLabel = document.getElementById('record-phase-label');
  const progressText = document.getElementById('record-progress-text');
  const progressBar = document.getElementById('record-progress-bar');

  let isBusy = false;

  const recorder = createRecorderController({
    durationMs: 2560,
    onProgress(elapsedMs, progressRatio) {
      const clamped = Math.min(2560, elapsedMs);
      progressText.textContent = `${(clamped / 1000).toFixed(2)} / 2.56 s`;
      progressBar.style.width = `${Math.min(100, progressRatio * 100)}%`;
    },
    onStateChange(state, message) {
      if (phaseLabel && message) phaseLabel.textContent = message;
      if (statusBanner && message) statusBanner.textContent = message;
      if (state === 'completed' || state === 'error') {
        retryBtn?.classList.remove('hidden');
      }
    }
  });

  async function executeInferenceFromSamples(samples) {
    if (isBusy) return;
    isBusy = true;
    startBtn.disabled = true;
    if (exampleBtn) exampleBtn.disabled = true;
    renderProcessingState('Записът се обработва на сървъра...');

    try {
      const csrfToken = document.querySelector('meta[name="csrf-token"]')?.content || '';
      const response = await fetch('/api/predictions/infer', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-CSRFToken': csrfToken
        },
        body: JSON.stringify({
          samples: samples.map((sample) => ({
            timestamp: sample.timestampMs ?? sample.elapsedMs,
            total_acc_x: sample.accX,
            total_acc_y: sample.accY,
            total_acc_z: sample.accZ,
            body_gyro_x: sample.gyroX,
            body_gyro_y: sample.gyroY,
            body_gyro_z: sample.gyroZ
          }))
        })
      });

      const body = await response.json();
      if (!response.ok) {
        const detail = body.errors?.join(' ') || body.message || 'Неуспешна сървърна прогноза.';
        throw new Error(detail);
      }

      const prediction = body.prediction;
      renderResultState({
        status: prediction.is_unknown ? 'unknown' : 'identified',
        personId: `Човек ${prediction.predicted_person}`,
        confidence: prediction.confidence,
        threshold: body.threshold,
        probabilities: body.scores
      });
    } catch (err) {
      renderResultState({
        status: 'error',
        errorType: err.code || 'prediction_failure',
        message: err.message || 'Възникна грешка при обработката.'
      });
    } finally {
      isBusy = false;
      startBtn.disabled = false;
      if (exampleBtn) exampleBtn.disabled = false;
    }
  }

  exampleBtn?.addEventListener('click', async () => {
    if (isBusy) return;
    isBusy = true;
    startBtn.disabled = true;
    exampleBtn.disabled = true;
    renderProcessingState('Тестовият пример се обработва на сървъра...');

    try {
      const response = await fetch('/api/predictions/example');
      const body = await response.json();
      if (!response.ok) {
        throw new Error(body.message || 'Неуспешна прогноза за тестовия пример.');
      }

      renderResultState({
        status: body.is_unknown ? 'unknown' : 'identified',
        personId: `Човек ${body.predicted_person}`,
        confidence: body.confidence,
        threshold: body.threshold,
        expectedPersonId: body.expected_model_person_id,
        isExample: true
      });
    } catch (err) {
      renderResultState({
        status: 'error',
        errorType: 'prediction_failure',
        message: err.message || 'Възникна грешка при обработката.'
      });
    } finally {
      isBusy = false;
      startBtn.disabled = false;
      exampleBtn.disabled = false;
    }
  });

  permissionBtn?.addEventListener('click', async () => {
    const res = await initSensorAccess();
    statusBanner.textContent = res.message;
  });

  startBtn?.addEventListener('click', async () => {
    if (isBusy) return;
    retryBtn?.classList.add('hidden');
    progressBar.style.width = '0%';
    progressText.textContent = '0.00 / 2.56 s';

    try {
      const recording = await recorder.recordWindow(collectSensorWindow);
      await executeInferenceFromSamples(recording.samples);
    } catch (err) {
      renderResultState({
        status: 'error',
        errorType: err.code || 'invalid_sensor_recording',
        message: err.message || 'Записът от сензорите е неуспешен.'
      });
    }
  });

  retryBtn?.addEventListener('click', () => {
    progressBar.style.width = '0%';
    progressText.textContent = '0.00 / 2.56 s';
    phaseLabel.textContent = 'Готов за запис';
    statusBanner.textContent = 'Готов за нов запис на походка.';
    retryBtn.classList.add('hidden');
  });

  initCsvUpload({
    onValidCsvParsed(samples) {
      executeInferenceFromSamples(samples);
    }
  });
}
