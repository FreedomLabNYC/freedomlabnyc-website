"""Render both membership routes and their shared browser configuration."""
from html import escape
import json
from pathlib import Path
from string import Template

DIRECTORY = Path(__file__).resolve().parents[1] / 'templates/membership'
TIERS = json.loads((DIRECTORY / 'tiers.json').read_text())
API_ORIGIN = 'https://api.freedomlab.nyc'


def tier_options():
    return ''.join(f'<option value="{escape(t["slug"])}">{escape(t["name"])} — ${t["monthly"]}/month</option>' for t in TIERS)


def client_config():
    config = dict(apiOrigin=API_ORIGIN, prices={t['slug']: t['monthly'] for t in TIERS})
    return 'window.membershipConfig = ' + json.dumps(config) + ';\n'


def render_landing(deposit):
    card = Template((DIRECTORY / 'card.tmpl').read_text())
    cards = []
    for tier in TIERS:
        slug, name, monthly = escape(tier['slug']), escape(tier['name']), tier['monthly']
        if deposit:
            action = (f'<button type="button" class="tier-cta" data-deposit-tier="{slug}" '
                      f'data-name="{name}" aria-controls="deposit-review" aria-expanded="false">Join {name} — ${monthly} deposit</button>')
        else:
            action = (f'<a class="tier-cta" href="/join/apply/?tier={slug}&amp;source=apply" '
                      f'aria-label="Apply for {name}">Apply</a>')
        benefits = ''.join(f'<li>{escape(b)}</li>' for b in tier['benefits'])
        cards.append(card.substitute(name=name, monthly=monthly, benefits=benefits, action=action))
    return Template((DIRECTORY / 'landing.tmpl').read_text()).substitute(
        cards='\n        '.join(cards),
        terms=('<noscript><p>Enable JavaScript to select a tier and review the deposit terms.</p></noscript>' if deposit else ''),
        note=((DIRECTORY / 'deposit-terms.tmpl').read_text().strip() if deposit else
              '<p class="soft-launch-note stage-note">Apply to be a founding member. Founding prices will be grandfathered in.</p>'))
