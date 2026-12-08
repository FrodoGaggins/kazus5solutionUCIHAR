export async function initSensorAccess() {
  if (typeof window === 'undefined' || !('DeviceMotionEvent' in window)) {
    return {
      supported: false,
      code: 'unsupported_device',
      message: 'Устройството или браузърът не поддържа сензори за движение (DeviceMotionEvent).'
    };
  }

  if (typeof DeviceMotionEvent.requestPermission === 'function') {
    try {
      const state = await DeviceMotionEvent.requestPermission();
      if (state === 'granted') {
        return {
          supported: true,
          message: 'Достъпът до сензорите за движение е разрешен.'
        };
      }
      return {
        supported: false,
        code: 'unsupported_device',
        message: 'Достъпът до сензорите беше отказан.'
      };
    } catch {
      return {
        supported: false,
        code: 'unsupported_device',
        message: 'Грешка при заявка за разрешение към сензорите.'
      };
    }
  }

  return {
    supported: true,
    message: 'Сензорите за движение са налични.'
  };
}

export function collectSensorWindow({ durationMs = 2560, onTick } = {}) {
  return new Promise((resolve, reject) => {
    if (!('DeviceMotionEvent' in window)) {
      const err = new Error('Браузърът не поддържа DeviceMotionEvent.');
      err.code = 'unsupported_device';
      reject(err);
      return;
    }

    const samples = [];
    const startPerf = performance.now();
    let lastEventPerf = null;

    const handleMotion = (event) => {
      const nowPerf = performance.now();
      const elapsedMs = nowPerf - startPerf;

      const accSource = event.accelerationIncludingGravity;
      const rotSource = event.rotationRate;

      const hasAcc =
        accSource &&
        typeof accSource.x === 'number' &&
        typeof accSource.y === 'number' &&
        typeof accSource.z === 'number';

      const hasRot =
        rotSource &&
        typeof rotSource.alpha === 'number' &&
        typeof rotSource.beta === 'number' &&
        typeof rotSource.gamma === 'number';

      if (hasAcc && hasRot) {
        const dtMs = lastEventPerf === null ? null : nowPerf - lastEventPerf;
        lastEventPerf = nowPerf;

        samples.push({
          timestampMs: event.timeStamp || nowPerf,
          elapsedMs,
          dtMs,
          accX: accSource.x / 9.80665,
          accY: accSource.y / 9.80665,
          accZ: accSource.z / 9.80665,
          gyroX: rotSource.alpha * Math.PI / 180,
          gyroY: rotSource.beta * Math.PI / 180,
          gyroZ: rotSource.gamma * Math.PI / 180
        });
      }

      if (typeof onTick === 'function') {
        onTick(elapsedMs, samples.length);
      }

      if (elapsedMs >= durationMs) {
        window.removeEventListener('devicemotion', handleMotion);
        resolve(samples);
      }
    };

    window.addEventListener('devicemotion', handleMotion, { passive: true });
  });
}
