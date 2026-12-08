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
  const btcEnabled = Boolean(membershipConfig.btcEnabled);
  const btcOrigin = membershipConfig.btcCheckoutOrigin;
  const btcBlocks = membershipConfig.btcBlocks || {};
  const consent = document.querySelector('#deposit-consent');
  const buttons = [...document.querySelectorAll('[data-deposit-tier]')];
  const status = document.querySelector('#deposit-status');
  const panel = document.querySelector('#deposit-review');
  const heading = document.querySelector('#deposit-heading');
  const next = document.querySelector('#deposit-continue');
  const notice = document.querySelector('#deposit-notice');
  const methodChoice = document.querySelector('#deposit-method-choice');
  const methodInputs = [...document.querySelectorAll('[name="deposit-method"]')];
  const btcPanel = document.querySelector('#btc-review');
  const btcHeading = document.querySelector('#btc-heading');
  const btcBlock = document.querySelector('#btc-block');
  const btcPrice = document.querySelector('#btc-price');
  const btcEmail = document.querySelector('#btc-email');
  const btcConsent = document.querySelector('#btc-consent');
  const btcContinue = document.querySelector('#btc-continue');
  const btcStatus = document.querySelector('#btc-status');
  const selectionKey = 'membership-deposit-selected';
  let selected, pending = false;

  const method = () => (btcEnabled && methodInputs.find(input => input.checked) || {}).value || 'card';

  function sync() {
    const btc = method() === 'btc';
    buttons.forEach(b => { b.disabled = pending; });
    next.disabled = pending || !selected || btc || !consent.checked;
    consent.disabled = pending || btc;
    if (btcEnabled) {
      btcContinue.disabled = pending || !selected || !btcConsent.checked
        || !btcEmail.value.trim() || !btcEmail.checkValidity();
      btcEmail.disabled = pending;
      btcConsent.disabled = pending;
      btcBlock.disabled = pending;
    }
  }

  function showBtc(show) {
    if (btcPanel) btcPanel.hidden = !show;
    if (panel) panel.hidden = show || !selected;
    if (show && btcHeading) btcHeading.focus();
  }

  function btcPriceLabel() {
    const blocks = btcBlocks[selected];
    if (!blocks) return '';
    const cents = blocks[btcBlock.value];
    return cents ? `$${cents / 100} for ${btcBlock.value} months of ${selected === 'pixel' ? 'Pixel' : selected.charAt(0).toUpperCase() + selected.slice(1)}` : '';
  }

  function select(button, focus) {
    selected = button.dataset.depositTier;
    try { sessionStorage.setItem(selectionKey, selected); } catch { /* Selection still works in memory. */ }
    buttons.forEach(b => b.setAttribute('aria-expanded', String(b === button)));
    heading.textContent = `${button.dataset.name} — $${membershipConfig.prices[selected]} deposit`;
    const blocks = btcBlocks[selected];
    if (btcEnabled && blocks) {
      btcBlock.innerHTML = Object.keys(blocks).sort((a, b) => a - b)
        .map(months => `<option value="${months}">${months} months — $${blocks[months] / 100}</option>`).join('');
    }
    const btc = method() === 'btc';
    if (btcEnabled && methodChoice) methodChoice.hidden = false;
    btcPrice.textContent = btcPriceLabel();
    consent.checked = false;
    btcConsent.checked = false;
    status.textContent = '';
    btcStatus.textContent = '';
    panel.hidden = btc;
    if (btcPanel) btcPanel.hidden = !btc;
    sync();
    if (focus) {
      notice.textContent = '';
      (btc ? btcHeading : heading).focus();
      (btc ? btcPanel : heading).scrollIntoView({ block: 'start' });
    }
  }

  buttons.forEach(b => b.addEventListener('click', () => { if (!pending) select(b, true); }));
  consent.addEventListener('change', sync);
  if (btcEnabled) {
    methodInputs.forEach(input => input.addEventListener('change', () => {
      const btc = method() === 'btc';
      showBtc(btc);
      if (!btc) heading.focus();
      sync();
    }));
    btcBlock.addEventListener('change', () => { btcPrice.textContent = btcPriceLabel(); sync(); });
    btcEmail.addEventListener('input', sync);
    btcConsent.addEventListener('change', sync);
  }
  window.addEventListener('pageshow', () => {
    pending = false;
    consent.checked = false;
    btcConsent.checked = false;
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
  if (btcEnabled) {
    btcContinue.addEventListener('click', async () => {
      if (pending || !selected || !btcConsent.checked || !btcEmail.checkValidity()) return;
      pending = true;
      sync();
      btcStatus.textContent = 'Creating your Bitcoin invoice…';
      try {
        const slot = 'membership-btc-attempt:' + selected;
        const attempt = sessionStorage.getItem(slot) || crypto.randomUUID();
        sessionStorage.setItem(slot, attempt);
        const response = await fetch(membershipConfig.apiOrigin + '/api/membership/btc/checkout', {
          method: 'POST', headers: { 'Content-Type': 'application/json', 'Idempotency-Key': attempt },
          body: JSON.stringify({
            tier: selected, months: Number(btcBlock.value),
            email: btcEmail.value.trim(), consent: true
          })
        });
        if (!response.ok) throw new Error();
        const url = new URL((await response.json()).url);
        if (url.origin !== btcOrigin || url.username || url.password) throw new Error();
        location.assign(url.href);
      } catch {
        pending = false;
        sync();
        btcStatus.textContent = 'The Bitcoin checkout could not open. Try again or email info@freedomlab.nyc.';
        btcStatus.focus();
      }
    });
  }
})();
