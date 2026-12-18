// src/utils/layout.js
// Measures the fixed header and the absolutely-positioned footer and
// writes both into styleTagId's textContent as a padding rule for
// contentSelector, so content isn't hidden underneath either bar, and as the
// custom properties --header-height and --footer-height on the same selector,
// which .content--center reads for its minimum height.
// Re-measures whenever either bar changes size: responsive text
// wrapping, a web font loading and the social icon row all move the
// footer's height.
//
// The style element is created here when the page has none: Astro does
// not emit an empty <style> written in a template.
//
// The header is shorter in its slim state, which scrolling toggles, so
// the header is measured only while it is not slim; the stylesheet's
// own top padding applies until the first measurement.
//
// contentSelector's own style attribute is never touched directly -
// the computed value becomes a real stylesheet rule generated at
// runtime instead, via styleTagId's own textContent.
function getStyleTag(id) {
  let tag = document.getElementById(id);
  if (!tag) {
    tag = document.createElement('style');
    tag.id = id;
    document.head.append(tag);
  }
  return tag;
}

export function initShellPadding(
  contentSelector,
  headerSelector,
  footerSelector,
  slimClass,
  styleTagId,
) {
  const header = document.querySelector(headerSelector);
  const footer = document.querySelector(footerSelector);
  if (!footer) return;
  const styleTag = getStyleTag(styleTagId);

  let top = null;

  function updatePadding() {
    if (header && !header.classList.contains(slimClass)) top = header.offsetHeight;
    const bottom = footer.offsetHeight;
    const rules = top === null ? [] : [`padding-top: ${top}px;`, `--header-height: ${top}px;`];
    rules.push(`padding-bottom: ${bottom}px;`, `--footer-height: ${bottom}px;`);
    styleTag.textContent = `${contentSelector} { ${rules.join(' ')} }`;
  }

  updatePadding();
  const observer = new ResizeObserver(updatePadding);
  observer.observe(footer);
  if (header) observer.observe(header);
}
