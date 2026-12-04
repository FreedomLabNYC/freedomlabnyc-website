(() => {
  const result = new URLSearchParams(location.search).get('deposit');
  if (result === 'complete') {
    location.replace('/join/confirmation/');
    return;
  }
  // Old waitlist bookmarks led to applications, never to payment.
  if (location.hash === '#waitlist-form') {
    location.replace('/apply/' + location.search + '#membership-options');
    return;
  }
  const consent = document.querySelector('#deposit-consent');
  const buttons = [...document.querySelectorAll('[data-deposit-tier]')];
  const status = document.querySelector('#deposit-status');
  const panel = document.querySelector('#deposit-review');
  const heading = document.querySelector('#deposit-heading');
  const next = document.querySelector('#deposit-continue');
  const notice = document.querySelector('#deposit-notice');
  const selectionKey = 'membership-deposit-selected';
  let selected, pending = false;
  function sync() {
    buttons.forEach(b => { b.disabled = pending; });
    next.disabled = pending || !selected || !consent.checked;
    consent.disabled = pending;
  }
  function select(button, focus) {
    selected = button.dataset.depositTier;
    try { sessionStorage.setItem(selectionKey, selected); } catch { /* Selection still works in memory. */ }
    buttons.forEach(b => b.setAttribute('aria-expanded', String(b === button)));
    heading.textContent = `${button.dataset.name} — $${membershipConfig.prices[selected]} deposit`;
    consent.checked = false;
    status.textContent = '';
    panel.hidden = false;
    sync();
    if (focus) { notice.textContent = ''; heading.focus(); heading.scrollIntoView({block: 'start'}); }
  }
  buttons.forEach(b => b.addEventListener('click', () => { if (!pending) select(b, true); }));
  consent.addEventListener('change', sync);
  window.addEventListener('pageshow', () => {
    pending = false;
    consent.checked = false;
    let saved = selected;
    try { saved = sessionStorage.getItem(selectionKey) || saved; } catch { /* Storage unavailable. */ }
    const button = buttons.find(b => b.dataset.depositTier === saved);
    if (button) select(button, false);
    sync();
    if (result === 'cancelled') {
      notice.textContent = 'Checkout was canceled. Review your selection or choose another tier to try again.';
      notice.focus();
    }
  });
  next.addEventListener('click', async () => {
    if (pending || !selected || !consent.checked) return;
    pending = true;
    sync();
    status.textContent = 'Opening checkout…';
    try {
      const slot = 'membership-deposit-attempt:' + selected;
      const attempt = sessionStorage.getItem(slot) || crypto.randomUUID();
      sessionStorage.setItem(slot, attempt);
      const response = await fetch(membershipConfig.apiOrigin + '/api/membership/deposit/checkout', {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'Idempotency-Key': attempt },
        body: JSON.stringify({ tier: selected, consent: true })
      });
      if (!response.ok) throw new Error();
      const url = new URL((await response.json()).url);
      if (url.origin !== 'https://checkout.stripe.com' || url.username || url.password) throw new Error();
      location.assign(url.href);
    } catch {
      pending = false;
      sync();
      status.textContent = 'Checkout could not open. Try again or email info@freedomlab.nyc.';
      status.focus();
    }
  });
})();
