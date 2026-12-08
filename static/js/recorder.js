export function validateRecordingWindow(samples, expectedDurationMs = 2560) {
  if (!Array.isArray(samples) || samples.length < 40) {
    const err = new Error('Недостатъчен брой валидни сензорни отчета за 2.56 секунди.');
    err.code = 'invalid_sensor_recording';
    throw err;
  }

  const intervals = samples
    .map((s) => s.dtMs)
    .filter((dt) => typeof dt === 'number' && Number.isFinite(dt) && dt > 0);

  const avgDtMs = intervals.length
    ? intervals.reduce((acc, v) => acc + v, 0) / intervals.length
    : expectedDurationMs / samples.length;

  const estimatedHz = 1000 / avgDtMs;

  if (estimatedHz < 15 || estimatedHz > 250) {
    const err = new Error(`Нестабилна честота на дискретизация (${estimatedHz.toFixed(1)} Hz).`);
    err.code = 'invalid_sensor_recording';
    throw err;
  }

  return {
    count: samples.length,
    avgDtMs,
    estimatedHz
  };
}

export function createRecorderController({ durationMs = 2560, onProgress, onStateChange } = {}) {
  let isRecording = false;

  async function recordWindow(collectorFn) {
    if (isRecording) {
      const err = new Error('Вече тече запис.');
      err.code = 'invalid_sensor_recording';
      throw err;
    }

    isRecording = true;
    onStateChange?.('recording', 'Записване на походката (2.56 s)...');

    const startedAt = performance.now();
    const timerId = window.setInterval(() => {
      const elapsed = performance.now() - startedAt;
      onProgress?.(elapsed, elapsed / durationMs);
    }, 50);

    try {
      const samples = await collectorFn({ durationMs });
      window.clearInterval(timerId);
      onProgress?.(durationMs, 1);

      const stats = validateRecordingWindow(samples, durationMs);
      onStateChange?.(
        'completed',
        `Записът завърши: ${stats.count} отчета (~${stats.estimatedHz.toFixed(1)} Hz).`
      );

      return { samples, stats };
    } catch (err) {
      window.clearInterval(timerId);
      onStateChange?.('error', err.message || 'Грешка при запис.');
      throw err;
    } finally {
      isRecording = false;
    }
  }

  return { recordWindow };
}
