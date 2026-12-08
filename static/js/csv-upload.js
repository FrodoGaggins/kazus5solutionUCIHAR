const DEFAULT_REQUIRED_COLUMNS = [
  'total_acc_x', 'total_acc_y', 'total_acc_z',
  'body_gyro_x', 'body_gyro_y', 'body_gyro_z'
];

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function parseAndValidateCsv(csvText, requiredColumns = DEFAULT_REQUIRED_COLUMNS) {
  const lines = csvText
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter((line) => line.length > 0);

  if (lines.length < 2) {
    const err = new Error('CSV файлът е празен или няма редове с данни.');
    err.code = 'invalid_csv';
    throw err;
  }

  const delimiter = lines[0].includes(';') && !lines[0].includes(',') ? ';' : ',';
  const headers = lines[0].split(delimiter).map((h) => h.trim().toLowerCase());

  const missingCols = requiredColumns.filter((col) => !headers.includes(col));
  if (missingCols.length > 0) {
    const err = new Error(`Липсват задължителни колони: ${missingCols.join(', ')}.`);
    err.code = 'invalid_csv';
    throw err;
  }

  const colIndices = Object.fromEntries(
    requiredColumns.map((col) => [col, headers.indexOf(col)])
  );
  const timestampIdx = headers.indexOf('timestamp') !== -1
    ? headers.indexOf('timestamp')
    : headers.indexOf('time_s');

  const samples = [];
  for (let i = 1; i < lines.length; i += 1) {
    const cells = lines[i].split(delimiter).map((c) => c.trim());
    if (cells.length < headers.length) {
      const err = new Error(`Непълен ред ${i + 1} в CSV файла.`);
      err.code = 'invalid_csv';
      throw err;
    }

    const rowObj = {};
    for (const col of requiredColumns) {
      const rawVal = cells[colIndices[col]];
      if (rawVal === '' || rawVal === null || rawVal === undefined) {
        const err = new Error(`Липсваща стойност за ${col} на ред ${i + 1}.`);
        err.code = 'invalid_csv';
        throw err;
      }
      const num = Number(rawVal);
      if (!Number.isFinite(num)) {
        const err = new Error(`Нечислова стойност за ${col} на ред ${i + 1}.`);
        err.code = 'invalid_csv';
        throw err;
      }
      rowObj[col] = num;
    }

    if (timestampIdx !== -1) {
      const ts = Number(cells[timestampIdx]);
      if (!Number.isFinite(ts)) {
        const err = new Error(`Невалиден timestamp на ред ${i + 1}.`);
        err.code = 'invalid_csv';
        throw err;
      }
      rowObj.timestampMs = ts;
    }

    samples.push({
      timestampMs: rowObj.timestampMs ?? i * 20,
      accX: rowObj.total_acc_x,
      accY: rowObj.total_acc_y,
      accZ: rowObj.total_acc_z,
      gyroX: rowObj.body_gyro_x,
      gyroY: rowObj.body_gyro_y,
      gyroZ: rowObj.body_gyro_z
    });
  }

  return samples;
}

export function initCsvUpload({ onValidCsvParsed } = {}) {
  const inputEl = document.getElementById('csv-file-input');
  const metaBox = document.getElementById('csv-selected-meta');
  const nameEl = document.getElementById('csv-file-name');
  const sizeEl = document.getElementById('csv-file-size');
  const removeBtn = document.getElementById('csv-remove-btn');
  const continueBtn = document.getElementById('csv-continue-btn');
  const errorBox = document.getElementById('csv-validation-error');
  const statusBox = document.getElementById('csv-processing-status');

  if (!inputEl || !continueBtn) return;

  let selectedFile = null;

  function showError(msg) {
    errorBox.textContent = msg;
    errorBox.classList.remove('hidden');
  }

  function clearError() {
    errorBox.textContent = '';
    errorBox.classList.add('hidden');
  }

  function resetSelection() {
    selectedFile = null;
    inputEl.value = '';
    metaBox.classList.add('hidden');
    continueBtn.disabled = true;
    clearError();
  }

  inputEl.addEventListener('change', () => {
    clearError();
    const file = inputEl.files && inputEl.files[0];
    if (!file) {
      resetSelection();
      return;
    }

    if (!file.name.toLowerCase().endsWith('.csv')) {
      resetSelection();
      showError('Моля, изберете файл с разширение .csv.');
      return;
    }

    selectedFile = file;
    nameEl.textContent = file.name;
    sizeEl.textContent = formatBytes(file.size);
    metaBox.classList.remove('hidden');
    continueBtn.disabled = false;
  });

  removeBtn?.addEventListener('click', resetSelection);

  continueBtn.addEventListener('click', async () => {
    if (!selectedFile) return;
    clearError();
    statusBox?.classList.remove('hidden');
    continueBtn.disabled = true;

    try {
      const text = await selectedFile.text();
      const requiredCols = window.GAIT_PREPROCESSING_CONFIG?.channels || DEFAULT_REQUIRED_COLUMNS;
      const samples = parseAndValidateCsv(text, requiredCols);
      onValidCsvParsed?.(samples);
    } catch (err) {
      showError(err.message || 'Невалиден CSV файл.');
    } finally {
      statusBox?.classList.add('hidden');
      continueBtn.disabled = false;
    }
  });
}
