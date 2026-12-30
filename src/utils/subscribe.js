// src/utils/subscribe.js
// Submits the sign-up form (components/Subscribe.astro) to the contact Worker's /subscribe route
// as JSON, and shows the outcome when the confirmation link sends the visitor back to the page.
// The endpoint and the messages come from data attributes that the component fills from
// config/subscribe.ts. PUBLIC_CONTACT_FORM_TOKEN is read when the site is built and is sent in
// the X-Contact-Form-Token header, as the Contact form does; a build without it sends an empty
// header, which the Worker answers with 403.
const TOKEN = import.meta.env.PUBLIC_CONTACT_FORM_TOKEN ?? '';

// The statuses the Worker puts in the address; each has a message on the result element.
const RESULT_STATUSES = ['confirmed', 'invalid', 'error'];

export function initSubscribeForm(formId) {
  const form = document.getElementById(formId);
  if (!form) return;
  const submit = form.querySelector('.form__submit');
  const status = form.querySelector('.form__status');
  const submitLabel = submit.textContent;

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    status.textContent = '';
    // A group of checkboxes cannot be required in HTML, so the choices are checked here.
    const data = new FormData(form);
    const subjects = data.getAll('subjects');
    const kinds = data.getAll('kinds');
    if (subjects.length === 0) {
      status.textContent = form.dataset.chooseSubject;
      return;
    }
    if (kinds.length === 0) {
      status.textContent = form.dataset.chooseKind;
      return;
    }
    submit.disabled = true;
    submit.textContent = form.dataset.sendingLabel;

    try {
      const response = await fetch(form.dataset.endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Contact-Form-Token': TOKEN,
        },
        // The off-screen field is the honeypot; the Worker reads it as `honeypot`.
        body: JSON.stringify({
          email: data.get('email'),
          frequency: data.get('frequency'),
          subjects,
          kinds,
          honeypot: data.get('company') ?? '',
        }),
      });
      if (!response.ok) {
        throw new Error(`Form submission failed with status ${response.status}`);
      }
      // The sent form gives way to its confirmation.
      status.textContent = form.dataset.success;
      form.replaceChildren(status);
    } catch (error) {
      console.error(error);
      status.textContent = form.dataset.error;
      submit.disabled = false;
      submit.textContent = submitLabel;
    }
  });
}

// Shows the message for the `status` in the page address and hides the form, so a visitor who
// followed the confirmation link sees the outcome and not an empty form. The outcome is
// centered in the window with .content--center; the sign-up form is not.
export function showSubscribeResult(formId, resultId) {
  const form = document.getElementById(formId);
  const result = document.getElementById(resultId);
  if (!form || !result) return;
  const status = new URLSearchParams(window.location.search).get('status');
  if (!RESULT_STATUSES.includes(status)) return;
  result.textContent = result.dataset[status];
  form.hidden = true;
  form.closest('main')?.classList.add('content--center');
}
