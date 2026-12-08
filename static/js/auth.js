const EMAIL_REGEX = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

function setFieldError(inputEl, message) {
  const errorEl = document.querySelector(`[data-error-for="${inputEl.id}"]`);
  if (!errorEl) return;
  if (message) {
    errorEl.textContent = message;
    errorEl.classList.remove('hidden');
    inputEl.setAttribute('aria-invalid', 'true');
  } else {
    errorEl.textContent = '';
    errorEl.classList.add('hidden');
    inputEl.removeAttribute('aria-invalid');
  }
}

function validateLoginForm(form) {
  const identifierInput = form.querySelector('[name="identifier"]');
  const passwordInput = form.querySelector('[name="password"]');
  let valid = true;

  if (!identifierInput.value.trim()) {
    setFieldError(identifierInput, 'Моля, въведете имейл или потребителско име.');
    valid = false;
  } else {
    setFieldError(identifierInput, '');
  }

  if (!passwordInput.value) {
    setFieldError(passwordInput, 'Моля, въведете парола.');
    valid = false;
  } else {
    setFieldError(passwordInput, '');
  }

  return valid;
}

function validateRegisterForm(form) {
  const usernameInput = form.querySelector('[name="username"]');
  const emailInput = form.querySelector('[name="email"]');
  const passwordInput = form.querySelector('[name="password"]');
  const confirmInput = form.querySelector('[name="password_confirm"]');
  let valid = true;

  if (!usernameInput.value.trim()) {
    setFieldError(usernameInput, 'Потребителското име е задължително.');
    valid = false;
  } else {
    setFieldError(usernameInput, '');
  }

  const emailVal = emailInput.value.trim();
  if (!emailVal) {
    setFieldError(emailInput, 'Имейлът е задължителен.');
    valid = false;
  } else if (!EMAIL_REGEX.test(emailVal)) {
    setFieldError(emailInput, 'Въведете валиден имейл адрес.');
    valid = false;
  } else {
    setFieldError(emailInput, '');
  }

  if (!passwordInput.value) {
    setFieldError(passwordInput, 'Паролата е задължителна.');
    valid = false;
  } else {
    setFieldError(passwordInput, '');
  }

  if (!confirmInput.value) {
    setFieldError(confirmInput, 'Моля, потвърдете паролата.');
    valid = false;
  } else if (passwordInput.value !== confirmInput.value) {
    setFieldError(confirmInput, 'Паролите не съвпадат.');
    valid = false;
  } else {
    setFieldError(confirmInput, '');
  }

  return valid;
}

export function initAuthForms() {
  const loginForm = document.getElementById('login-form');
  const registerForm = document.getElementById('register-form');
  const activeForm = loginForm || registerForm;
  if (!activeForm) return;

  let isSubmitting = false;

  activeForm.addEventListener('submit', (event) => {
    if (isSubmitting) {
      event.preventDefault();
      return;
    }

    const isValid = loginForm
      ? validateLoginForm(loginForm)
      : validateRegisterForm(registerForm);

    if (!isValid) {
      event.preventDefault();
      return;
    }

    isSubmitting = true;
    const submitBtn = activeForm.querySelector('button[type="submit"]');
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.classList.add('opacity-60', 'cursor-not-allowed');
    }
  });
}
