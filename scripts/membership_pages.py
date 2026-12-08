"""Render both membership routes and their shared browser configuration."""
from html import escape
import json
from pathlib import Path
from string import Template

DIRECTORY = Path(__file__).resolve().parents[1] / 'templates/membership'
TIERS = json.loads((DIRECTORY / 'tiers.json').read_text())
BENEFITS = json.loads((DIRECTORY / 'benefits.json').read_text())
API_ORIGIN = 'https://api.freedomlab.nyc'


def shared_benefits():
    """Benefits offered by more than one tier, for cross-tier color coding."""
    return {b['benefit'] for b in BENEFITS if len(b['tiers']) > 1}


def tier_benefits(slug):
    """A tier's benefits: unshared ones first, matrix order within each group."""
    shared = shared_benefits()
    mine = [b['benefit'] for b in BENEFITS if slug in b['tiers']]
    return [b for b in mine if b not in shared] + [b for b in mine if b in shared]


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
        shared = shared_benefits()
        benefits = ''.join(
            f'<li class="benefit-shared">{escape(b)}</li>' if b in shared else f'<li>{escape(b)}</li>'
            for b in tier_benefits(slug)
        )
        cards.append(card.substitute(name=name, monthly=monthly, benefits=benefits, action=action))
    return Template((DIRECTORY / 'landing.tmpl').read_text()).substitute(
        cards='\n        '.join(cards),
        legend='<p class="soft-launch-note stage-note benefit-legend">Gold bullets mark benefits included in more than one tier.</p>',
        terms=('<noscript><p>Enable JavaScript to select a tier and review the deposit terms.</p></noscript>' if deposit else ''),
        note=((DIRECTORY / 'deposit-terms.tmpl').read_text().strip() if deposit else
              '<p class="soft-launch-note stage-note">Apply to be a founding member. Founding prices will be grandfathered in.</p>'))
