// src/utils/share.js
// Wires each [data-share] button of a chapter page to the browser's share sheet; a browser
// without one gets the page address copied to the clipboard. The confirmation or failure text
// comes from the button's data-copied and data-failed attributes and appears in the status
// element marked data-share-status for three seconds.
const STATUS_SECONDS = 3;

export function initShareButtons() {
  document.querySelectorAll('[data-share]').forEach((button) => {
    const status = document.querySelector('[data-share-status]');

    function say(text) {
      if (!status) return;
      status.textContent = text;
      setTimeout(() => {
        status.textContent = '';
      }, STATUS_SECONDS * 1000);
    }

    button.addEventListener('click', async () => {
      const url = window.location.origin + window.location.pathname;
      try {
        if (navigator.share) {
          await navigator.share({ title: document.title, url });
          return;
        }
        await navigator.clipboard.writeText(url);
        say(button.dataset.copied);
      } catch (error) {
        // Closing the share sheet rejects with AbortError; that is not a failure.
        if (error instanceof DOMException && error.name === 'AbortError') return;
        console.error(error);
        say(button.dataset.failed);
      }
    });
  });
}
