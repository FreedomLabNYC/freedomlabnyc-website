(() => {
  // Old waitlist bookmarks led to applications, never to payment.
  if (location.hash === '#waitlist-form') {
    location.replace('/apply/' + location.search + '#membership-options');
    return;
  }
  const consent = document.querySelector('#deposit-consent');
  const buttons = [...document.querySelectorAll('[data-deposit-tier]')];
  const status = document.querySelector('#deposit-status');
  const result = new URLSearchParams(location.search).get('deposit');
  if (result === 'complete' || result === 'cancelled') {
    // The return URL is not proof of payment. Don't encourage a second deposit.
    status.textContent = result === 'complete'
      ? 'You’ve returned from checkout. Check your email for a payment receipt before starting another deposit.'
      : 'Checkout was canceled. You can select a tier below to try again.';
    document.querySelector('.deposit-terms h2').after(status);
    status.focus();
    if (result === 'complete') { consent.disabled = true; return; }
  }
  let pending = false;
  function sync() {
    buttons.forEach(button => { button.disabled = pending || !consent.checked; });
    consent.disabled = pending;
  }
  consent.addEventListener('change', sync);
  window.addEventListener('pageshow', () => { pending = false; if (!result) status.textContent = ''; sync(); });
  sync();
  buttons.forEach(button => button.addEventListener('click', async () => {
    if (pending || !consent.checked) return;
    pending = true;
    sync();
    status.textContent = 'Opening checkout…';
    try {
      const slot = 'membership-deposit-attempt:' + button.dataset.depositTier;
      const attempt = sessionStorage.getItem(slot) || crypto.randomUUID();
      sessionStorage.setItem(slot, attempt);
      const response = await fetch(membershipConfig.apiOrigin + '/api/membership/deposit/checkout', {
        method: 'POST', headers: { 'Content-Type': 'application/json', 'Idempotency-Key': attempt },
        body: JSON.stringify({ tier: button.dataset.depositTier, consent: true })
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
  }));
})();
