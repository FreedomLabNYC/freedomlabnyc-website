"""Browser smoke for the built site. All external writes are intercepted.

Requires Python Playwright + Chromium. Optional screenshot: MEMBERSHIP_QA_PNG.
"""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
import os
from playwright.sync_api import sync_playwright, expect

SITE = Path(__file__).resolve().parents[1] / '_site'
API = 'https://api.freedomlab.nyc'
CHECKOUT = 'https://checkout.stripe.com/c/pay/qa-fixture'

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, format, *args): pass


def smoke():
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=str(SITE))) as http:
        Thread(target=http.serve_forever, daemon=True).start()
        base = os.environ.get('MEMBERSHIP_QA_BASE', f'http://127.0.0.1:{http.server_port}').rstrip('/')
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(service_workers='block', has_touch=True, viewport={'width': 1280, 'height': 820})
            page.set_default_timeout(6000)
            errors, requests, keys = [], [], []
            page.on('pageerror', lambda exc: errors.append(str(exc)))
            page.on('console', lambda msg: errors.append(msg.text) if msg.type == 'error' else None)

            def route(r):
                url = r.request.url
                if url.startswith(base + '/') and r.request.method == 'GET': return r.continue_()
                # Keep the deployed script's SRI check meaningful, but never send telemetry.
                if r.request.method == 'GET' and url.startswith('https://static.cloudflareinsights.com/beacon.min.js/'):
                    return r.continue_()
                if url.partition('?')[0] == base + '/cdn-cgi/rum' and r.request.method == 'POST': return r.fulfill(status=204)
                if url == CHECKOUT: return r.fulfill(body='Checkout fixture')
                if url.startswith(API + '/') and r.request.method == 'POST':
                    requests.append((url, r.request.post_data_json))
                    if url == API + '/applications': return r.fulfill(json={'ok': True})
                    if url == API + '/api/membership/deposit/checkout':
                        keys.append(r.request.headers.get('idempotency-key'))
                        # First attempt: reject an untrusted redirect and permit retry.
                        return r.fulfill(json={'url': CHECKOUT if len(requests) > 2 else 'https://example.invalid/'})
                if r.request.method != 'GET': errors.append('Unexpected write: ' + url)
                return r.fulfill(status=200, body='')
            page.route('**/*', route)
            page.goto(base + '/apply/')
            expect(page.locator('.stage-tier')).to_have_count(3)
            page.get_by_role('link', name='Apply for Torch').click()
            expect(page.locator('h1')).to_have_text('Membership Application')
            expect(page.locator('#membership-tier')).to_have_value('torchbearer')
            page.get_by_role('button', name='Submit application').click()
            expect(page.locator('.apply-status')).to_contain_text('required fields')
            for key, value in dict(first_name='QA', last_name='Fixture', email='qa@example.invalid', freedom_tech_interests='Self-hosting').items():
                page.locator(f'[name="{key}"]').fill(value)
            for i in range(3): page.locator('[data-interest-rank]').nth(i).select_option(str(i+1))
            page.get_by_role('button', name='Submit application').click()
            expect(page.locator('.apply-success')).to_be_visible()
            assert requests[0][0] == API + '/applications'
            assert requests[0][1]['membership_tier'] == 'torchbearer' and requests[0][1]['monthly_budget'] == 250
            page.goto(base + '/join/apply/?tier=sparkmaker&source=join#waitlist-form')
            expect(page.locator('#membership-tier')).to_have_value('sparkmaker')
            page.goto(base + '/join/apply/')
            page.locator('#membership-tier').select_option('flamekeeper')
            expect(page.locator('#membership-tier')).to_have_value('flamekeeper')
            page.goto(base + '/join/#waitlist-form'); page.wait_for_url('**/apply/#membership-options')
            page.goto(base + '/join/')
            for width in [1280, 390]:
                page.set_viewport_size({'width':width, 'height':844})
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            page.locator('#hamburger').click(); expect(page.locator('#navMenu a[href="/apply/"]')).to_be_visible()
            page.locator('#hamburger').click()
            checkbox = page.get_by_role('checkbox')
            button = page.get_by_role('button', name='Continue to Stripe')
            for width in (1280, 390):
                page.set_viewport_size({'width':width, 'height':844})
                for slug, tier, price in [('sparkmaker','Spark',100), ('torchbearer','Torch',250), ('flamekeeper','Fire',400)]:
                    choice = page.locator(f'[data-deposit-tier="{slug}"]')
                    expect(choice).to_be_enabled()
                    choice.focus(); choice.press('Enter') if width == 1280 else choice.tap()
                    heading = page.locator('#deposit-heading')
                    expect(heading).to_be_focused(); expect(heading).to_contain_text(tier)
                    expect(heading).to_contain_text(f'${price}')
                    expect(button).to_be_disabled(); expect(checkbox).not_to_be_checked()
                    heading.press('Tab'); expect(checkbox).to_be_focused(); checkbox.press('Space')
                    expect(button).to_be_enabled(); checkbox.press('Tab'); expect(button).to_be_focused()
                    assert len(requests) == 1 and page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                if os.environ.get('MEMBERSHIP_QA_PNG'):
                    page.screenshot(path=os.environ['MEMBERSHIP_QA_PNG'].replace('.png', f'-{width}.png'))
            button.press('Enter'); expect(page.locator('#deposit-status')).to_contain_text('Checkout could not open')
            button.focus(); button.press('Enter'); page.wait_for_url(CHECKOUT)
            assert requests[1:] == [(API + '/api/membership/deposit/checkout', {'tier':'flamekeeper', 'consent':True})] * 2
            confirmation = base + '/join/confirmation/'
            page.goto(base + '/join/?deposit=complete&unused=discard#waitlist-form')
            page.wait_for_url(confirmation)
            for width in (320, 390, 1280):
                page.set_viewport_size({'width':width, 'height':844})
                response = page.reload()
                assert response and response.ok and response.url == confirmation
                expect(page.get_by_role('heading', name='Check your email')).to_be_visible()
                expect(page.locator('main')).to_contain_text('one calendar month after activation')
                expect(page.locator('main button, form, [data-deposit-tier]')).to_have_count(0)
                support = page.get_by_role('link', name='info@freedomlab.nyc', exact=True).first
                expect(support).to_have_attribute('href', 'mailto:info@freedomlab.nyc')
                support.focus(); expect(support).to_be_focused()
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                if width == 390 and os.environ.get('CONFIRMATION_QA_PNG'):
                    page.screenshot(path=os.environ['CONFIRMATION_QA_PNG'])
            assert len(requests) == 3
            page.goto(base + '/join/?deposit=cancelled')
            expect(page.locator('#deposit-notice')).to_contain_text('canceled')
            expect(page.locator('#deposit-heading')).to_contain_text('Fire'); expect(checkbox).not_to_be_checked()
            expect(button).to_be_disabled()
            from uuid import UUID
            assert len(keys) == 2 and keys[0] == keys[1] and UUID(keys[0]).version == 4
            nojs = browser.new_page(java_script_enabled=False, viewport={'width':390,'height':844})
            nojs.route('**/*', route)
            nojs.goto(base + '/join/'); expect(nojs.locator('#membership-options noscript p')).to_be_visible()
            nojs.goto(base + '/apply/'); expect(nojs.locator('#navMenu a[href="/apply/"]')).to_be_visible()
            expect(nojs.locator('.tier-cta')).to_have_count(3)
            assert not errors, errors
            browser.close()
        http.shutdown()
    print('Chromium passed: desktop/mobile, applications, legacy bookmark, consent, failure/retry, checkout redirect, no-JS navigation; zero unexpected browser errors or external writes.')

if __name__ == '__main__': smoke()
