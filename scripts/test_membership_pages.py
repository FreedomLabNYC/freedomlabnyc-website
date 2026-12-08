"""Run after scripts/build-site.py."""
from pathlib import Path
import hashlib
import json
import re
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

    def test_membership_config_is_cache_busted(self):
        """Pages must load the generated config with its content-hash version,
        so a stale cached config can never break tier preselection."""
        config = (SITE / 'js/membership-config.js').read_text()
        version = hashlib.sha256(config.encode()).hexdigest()[:10]
        for rel in ('join/apply/index.html', 'join/index.html'):
            body = (SITE / rel).read_text()
            self.assertIn(f'/js/membership-config.js?v={version}', body, rel)
            self.assertNotIn('/js/membership-config.js"', body, rel)

    def test_deposits_private(self):
        body = (SITE / 'join/index.html').read_text()
        self.assertIn('noindex', body)
        self.assertEqual(body.count('data-deposit-tier='), 4)
        self.assertNotIn('freedomlab.nyc/join/</loc>', (SITE/'sitemap.xml').read_text())

    def test_benefit_order_and_colors(self):
        """Deterministic matrix rules rendered: pinned benefits first, then
        tier uniques, then other shared benefits. Gold = the same privilege
        across multiple tiers; discounts and tier-specific perks stay white."""
        body = (SITE / 'apply/index.html').read_text()
        expected = {
            'Spark': ['Two coworking days each week',
                      '50% off paid events',
                      'Early access to all events',
                      'Member-only events and workshops',
                      'Member group chat',
                      'Guest privileges'],
            'Torch': ['24/7 access',
                      '50% off paid events',
                      'Early access to all events',
                      'Member-only events and workshops',
                      'Member group chat',
                      'Guest privileges'],
            'Fire': ['24/7 access',
                     'Free access to all events',
                     'Mail handling',
                     'Early access to all events',
                     'Member-only events and workshops',
                     'Member group chat',
                     'Guest privileges'],
            'Pixel': ['Monthly day pass (stackable for up to 3 days)',
                      'Member-only events and workshops',
                      'Member group chat'],
        }
        for name, want in expected.items():
            segment = body.split(f'>{name}</p>', 1)[1].split('</ul>', 1)[0]
            got = re.findall(r'<li(?: class="[^"]*")?>(.*?)</li>', segment)
            self.assertEqual(got, want, f'{name} benefit order')
        # Gold: included across the board (every non-digital tier).
        for benefit in ('Early access to all events', 'Member-only events and workshops',
                        'Member group chat', 'Guest privileges'):
            self.assertIn(f'<li class="benefit-shared">{benefit}</li>', body)
        # White: partial coverage and tier-specific perks, pinned or not.
        for benefit in ('24/7 access', '50% off paid events', 'Two coworking days each week',
                        'Free access to all events', 'Mail handling'):
            self.assertIn(f'<li>{benefit}</li>', body)
        self.assertNotIn('Gold bullets', body)
        self.assertNotIn('t-shirt', body)
        self.assertEqual(body.count('class="stage-tier"'), 3)
        self.assertIn('class="pixel-row"', body)
        self.assertIn('Founding membership is open', body)

    def test_matrix_schema(self):
        """Guardrail for hand edits to the privilege matrix."""
        root = Path(__file__).resolve().parents[1]
        tiers = json.loads((root / 'templates/membership/tiers.json').read_text())
        slugs = set()
        for t in tiers:
            self.assertIn(set(t), ({'slug', 'name', 'monthly'}, {'slug', 'name', 'monthly', 'digital'}), t)
            self.assertTrue(t['name'] and isinstance(t['monthly'], int))
            slugs.add(t['slug'])
        rows = json.loads((root / 'templates/membership/benefits.json').read_text())
        names = [r['benefit'] for r in rows]
        self.assertEqual(len(names), len(set(names)), 'duplicate benefit rows')
        for row in rows:
            self.assertTrue(str(row['benefit']).strip())
            self.assertTrue(row['tiers'])
            self.assertLessEqual(set(row['tiers']), slugs, row['benefit'])
            self.assertIn(set(row), ({'benefit', 'tiers'}, {'benefit', 'tiers', 'pin'},
                                     {'benefit', 'tiers', 'shared_color'},
                                     {'benefit', 'tiers', 'pin', 'shared_color'}),
                          f"unexpected keys in {row['benefit']!r}")
            if 'pin' in row:
                self.assertEqual(row['pin'], 'top')
            if 'shared_color' in row:
                self.assertIn(row['shared_color'], (True, False))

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
