// src/utils/contact.js
// Submits the Contact form (components/Contact.astro) to the contact Worker as JSON. The
// endpoint and the messages come from the form's data attributes, which the component fills from
// utils/contact.config.ts. PUBLIC_CONTACT_FORM_TOKEN is read when the site is built and is sent
// in the X-Contact-Form-Token header; a build without it sends an empty header, which the Worker
// answers with 403.
const TOKEN = import.meta.env.PUBLIC_CONTACT_FORM_TOKEN ?? '';

export function initContactForm(formId) {
  const form = document.getElementById(formId);
  if (!form) return;
  const submit = form.querySelector('.form__submit');
  const status = form.querySelector('.form__status');
  const submitLabel = submit.textContent;

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    status.textContent = '';
    submit.disabled = true;
    submit.textContent = form.dataset.sendingLabel;

    // The off-screen field is the honeypot; the Worker reads it as `honeypot`.
    const { company = '', ...fields } = Object.fromEntries(new FormData(form));

    try {
      const response = await fetch(form.dataset.endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Contact-Form-Token': TOKEN,
        },
        body: JSON.stringify({ ...fields, honeypot: company }),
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
