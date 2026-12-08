const ERROR_TITLES = {
  invalid_sensor_recording: 'Невалиден сензорен запис',
  invalid_csv: 'Невалиден CSV файл',
  unsupported_device: 'Неподдържано устройство или липсващ достъп',
  model_loading_failure: 'Грешка при зареждане на модела',
  prediction_failure: 'Грешка при прогнозиране',
  low_confidence: 'Ниска сигурност на прогнозата'
};

export function renderProcessingState(message = 'Изчислява се прогноза...') {
  const container = document.getElementById('result-content');
  if (!container) return;

  container.innerHTML = `
    <div class="rounded-xl bg-brand-50 border border-brand-200 p-4 text-sm font-medium text-brand-900">
      ${message}
    </div>
  `;
}

export function renderResultState(result) {
  const container = document.getElementById('result-content');
  if (!container) return;
  const exampleNote = result.isExample && Number.isInteger(result.expectedPersonId)
    ? `<p class="text-xs text-slate-600">Запазен изход при експорта: човек ${result.expectedPersonId}. Това проверява повторяемостта на модела, не истинската самоличност или точността върху нови данни.</p>`
    : '';

  if (result.status === 'identified') {
    const confidencePct = (result.confidence * 100).toFixed(1);
    container.innerHTML = `
      <div class="rounded-xl bg-emerald-50 border border-emerald-200 p-5 space-y-2">
        <div class="flex items-center justify-between gap-2">
          <span class="text-xs font-semibold uppercase tracking-wider text-emerald-800">Идентифициран</span>
          <span class="text-sm font-bold text-emerald-900">Оценка на модела: ${confidencePct}%</span>
        </div>
        <p class="text-xl font-bold text-slate-900">${result.personId}</p>
        <p class="text-xs text-slate-600">
          Стойността отразява изходната вероятност на модела и не представлява абсолютна гаранция за самоличност.
        </p>
        ${exampleNote}
      </div>
    `;
    return;
  }

  if (result.status === 'unknown') {
    const confidencePct = (result.confidence * 100).toFixed(1);
    container.innerHTML = `
      <div class="rounded-xl bg-amber-50 border border-amber-200 p-5 space-y-2">
        <span class="text-xs font-semibold uppercase tracking-wider text-amber-800">Unknown</span>
        <p class="text-lg font-bold text-slate-900">Непозната или непотвърдена походка</p>
        <p class="text-sm text-slate-700">
          Записът е недостатъчен за надеждна идентификация (максимална вероятност ${confidencePct}% под зададения праг). Опитайте отново с равномерен запис за 2.56 секунди.
        </p>
        ${exampleNote}
      </div>
    `;
    return;
  }

  const title = ERROR_TITLES[result.errorType] || 'Грешка';
  container.innerHTML = `
    <div class="rounded-xl bg-rose-50 border border-rose-200 p-5 space-y-1.5" role="alert">
      <p class="text-sm font-bold text-rose-900">${title}</p>
      <p class="text-sm text-rose-800">${result.message || 'Възникна грешка.'}</p>
    </div>
  `;
}
