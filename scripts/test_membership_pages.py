"""Run after scripts/build-site.py."""
from pathlib import Path
import unittest
from html.parser import HTMLParser
from urllib.parse import urljoin, urlsplit

class Anchors(HTMLParser):
    def __init__(self):
        super().__init__()
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag == "a":
            self.hrefs.append(dict(attrs).get("href") or "")

SITE = Path(__file__).resolve().parents[1] / '_site'

class MembershipPages(unittest.TestCase):
    def test_application_options(self):
        path = SITE / 'apply/index.html'
        self.assertTrue(path.is_file(), 'public application landing page missing')
        body = path.read_text()
        for slug in ('pixel', 'sparkmaker', 'torchbearer', 'flamekeeper'):
            self.assertIn(f'/join/apply/?tier={slug}', body)
        self.assertNotIn('membership-deposit.js', body)

    def test_deposits_private(self):
        body = (SITE / 'join/index.html').read_text()
        self.assertIn('noindex', body)
        self.assertEqual(body.count('data-deposit-tier='), 4)
        self.assertNotIn('freedomlab.nyc/join/</loc>', (SITE/'sitemap.xml').read_text())

    def test_shared_benefits_marked_and_ordered(self):
        body = (SITE / 'apply/index.html').read_text()
        for benefit in ('50% off paid events', 'Member-only events and workshops', 'Guest privileges'):
            self.assertIn(f'<li class="benefit-shared">{benefit}</li>', body)
        self.assertIn('<li>Two coworking days each week</li>', body)
        self.assertIn('<li>Access to member group chat</li>', body)
        # Unshared benefits sit above every shared one on the Fire card.
        fire = body.split('Fire</p>', 1)[1].split('</article>', 1)[0]
        self.assertLess(fire.index('Free access to all events'), fire.index('benefit-shared'))
        self.assertLess(fire.index('Mail handling'), fire.index('benefit-shared'))
        self.assertNotIn('Gold bullets mark benefits', body)
        self.assertIn('Founding membership is open', body)
        self.assertEqual(body.count('class="stage-tier"'), 3)
        self.assertIn('class="pixel-row"', body)
        self.assertNotIn('t-shirt', body)

    def test_cancellation_terms(self):
        for route in ('join', 'join/confirmation'):
            body = (SITE / route / 'index.html').read_text()
            self.assertIn('we’ll refund your deposit in full', body)
            self.assertIn('Cancel before your next renewal to avoid the next charge.', body)
        self.assertIn('aria-describedby="deposit-cancellation"', (SITE / 'join/index.html').read_text())

    def test_deposit_not_linked_from_site(self):
        for path in SITE.rglob('*.html'):
            parser = Anchors()
            parser.feed(path.read_text(errors='replace'))
            base = 'https://freedomlab.nyc/' + path.relative_to(SITE).as_posix()
            for href in parser.hrefs:
                if not href or href.startswith('#'):
                    continue
                target = urlsplit(urljoin(base, href))
                if target.hostname == 'freedomlab.nyc':
                    self.assertNotIn(target.path.rstrip('/'), ('/join', '/join/index.html'), str(path))

if __name__ == '__main__':
    unittest.main()
