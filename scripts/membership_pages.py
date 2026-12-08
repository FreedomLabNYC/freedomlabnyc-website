"""Render both membership routes and their shared browser configuration."""
from html import escape
import json
from pathlib import Path
from string import Template

DIRECTORY = Path(__file__).resolve().parents[1] / 'templates/membership'
TIERS = json.loads((DIRECTORY / 'tiers.json').read_text())
BENEFITS = json.loads((DIRECTORY / 'benefits.json').read_text())
API_ORIGIN = 'https://api.freedomlab.nyc'

# 9x11 pixel-art icons in Freedom Lab greens. '.' is transparent.
GREENS = {'a': '#0f6b12', 'b': '#1f8f0a', 'c': '#32d011', 'y': '#6fe24a', 'w': '#d9fbd0',
          'h': '#9df38b', 's': '#2b3d2c', 'S': '#1b271c'}
SPRITES = {
    'pixel': ['.........', '.........', '.........', '..ccccc..', '..chhcc..', '..chccc..', '..ccccb..', '..cccbb..', '.........', '.........', '.........'],
    'sparkmaker': ['.........', '....c....', '.b..c..b.', '..b.y.b..', '...ywy...', 'cyywwwyyc', '...ywy...', '..b.y.b..', '.b..c..b.', '....c....', '.........'],
    'torchbearer': ['....y....', '...ywy...', '..ycwcy..', '..cywyc..', '..bcycb..', '...bab...', '..sssss..', '...sSs...', '...sSs...', '...sSs...', '...SSS...'],
    'flamekeeper': ['....a....', '...aa..a.', '..aba.aa.', '.abbbaba.', '.abcbbba.', 'abccycbba', 'abcywycba', 'abccwccba', '.abcycba.', '..abbba..', '...aaa...'],
    'unlock': ['...hhh...', '..h...h..', '..h...h..', '..h......', '..h......', '.bbbbbbb.', '.bcccccb.', '.bccwccb.', '.bccwccb.', '.bcccccb.', '.bbbbbbb.'],
}


def sprite(key):
    rects = ''.join(f'<rect x="{x}" y="{y}" width="1.02" height="1.02" fill="{GREENS[ch]}"/>'
                    for y, row in enumerate(SPRITES[key]) for x, ch in enumerate(row) if ch != '.')
    return (f'<svg class="tier-sprite" viewBox="0 0 9 11" shape-rendering="crispEdges" '
            f'aria-hidden="true" focusable="false">{rects}</svg>')


def core_slugs():
    """Slugs of every non-digital tier — the 'across the board' lineup."""
    return {t['slug'] for t in TIERS if not t.get('digital')}


def shared_benefits():
    """Benefits rendered gold: offered across the board, i.e. by every
    non-digital tier. Anything absent from even one core tier stays white."""
    core = core_slugs()
    return {b['benefit'] for b in BENEFITS if core <= set(b['tiers'])}


def tier_benefits(slug):
    """Deterministic card order: pinned benefits first (matrix order), then
    white benefits (not across the board: tier-specific perks, discounts,
    partial coverage), then gold benefits (across the board)."""
    gold = shared_benefits()
    mine = [b['benefit'] for b in BENEFITS if slug in b['tiers']]
    pinned = [b['benefit'] for b in BENEFITS if slug in b['tiers'] and b.get('pin') == 'top']
    rest = [b for b in mine if b not in pinned]
    return pinned + [b for b in rest if b not in gold] + [b for b in rest if b in gold]


def tier_options():
    return ''.join(f'<option value="{escape(t["slug"])}">{escape(t["name"])} — ${t["monthly"]}/month</option>' for t in TIERS)


# Bitcoin prepaid blocks — mirrors crm_bridge/crm_stack BLOCKS (kept in sync
# by the shared tier registry; owner-approved 2026-12-07: 20% off 6-mo, 30% off 12-mo).
BTC_BLOCKS = {
    "pixel": {6: 12000, 12: 21000},
    "sparkmaker": {6: 48000, 12: 84000},
    "torchbearer": {6: 120000, 12: 210000},
    "flamekeeper": {6: 192000, 12: 336000},
}
BTC_CHECKOUT_ORIGIN = "https://pay.freedomlab.nyc"


def client_config():
    config = dict(
        apiOrigin=API_ORIGIN,
        prices={t['slug']: t['monthly'] for t in TIERS},
        btcEnabled=False,
        btcCheckoutOrigin=BTC_CHECKOUT_ORIGIN,
        btcBlocks=BTC_BLOCKS,
    )
    return 'window.membershipConfig = ' + json.dumps(config) + ';\n'


def render_landing(deposit):
    card = Template((DIRECTORY / 'card.tmpl').read_text())
    row = Template((DIRECTORY / 'pixel-row.tmpl').read_text())
    cards = []
    pixel = ''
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
        fields = dict(name=name, monthly=monthly, benefits=benefits, action=action, sprite=sprite(tier['slug']))
        if tier['slug'] == 'pixel':
            pixel = row.substitute(fields)
        else:
            cards.append(card.substitute(fields))
    return Template((DIRECTORY / 'landing.tmpl').read_text()).substitute(
        cards='\n        '.join(cards),
        pixel=pixel,
        banner=Template((DIRECTORY / 'founding-banner.tmpl').read_text()).substitute(sprite=sprite('unlock')),
        terms=('<noscript><p>Enable JavaScript to select a tier and review the deposit terms.</p></noscript>' if deposit else ''),
        note=((DIRECTORY / 'deposit-terms.tmpl').read_text().strip() if deposit else ''))
