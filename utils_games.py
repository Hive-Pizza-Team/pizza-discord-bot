"""Helpers for game Discord commands (Splinterlands, Exode, Rising Star)."""
import requests

from utils import fmt_amount, fmt_usd, make_embed, md_link, set_source

_SPLINTERLANDS_STATS = (
    ('modern_rating', 'Modern'),
    ('wild_rating', 'Wild'),
    ('survival_rating', 'Survival'),
    ('foundation_rating', 'Foundation'),
    ('collection_power', 'Collection power'),
    ('rating', 'Rating'),
    ('battles', 'Battles'),
    ('wins', 'Wins'),
)


def build_splinterlands_embed(player: str):
    """Fetch Splinterlands player details and return an embed."""
    profile = requests.get(
        'https://api2.splinterlands.com/players/details',
        params={'name': player},
        timeout=10,
    ).json()

    headline = ''
    for key in ('modern_rating', 'rating'):
        if key in profile and _is_stat(profile[key]):
            headline = '**%s**' % fmt_amount(profile[key], 0)
            break

    profile_url = 'https://splinterlands.com/@%s' % player
    embed = make_embed(title=player, description=headline)
    set_source(embed, 'Splinterlands', profile_url)

    for key, label in _SPLINTERLANDS_STATS:
        if key not in profile or not _is_stat(profile[key]):
            continue
        embed.add_field(
            name=label, value=fmt_amount(profile[key], 0), inline=True)

    guild = profile.get('guild')
    if isinstance(guild, dict) and guild.get('name'):
        embed.add_field(name='Guild', value=str(guild['name']), inline=True)

    return embed


def _is_stat(value) -> bool:
    return not isinstance(value, (dict, list))


def build_exode_cards_embed(player: str):
    """Fetch Exode card/pack collection summary and return an embed."""
    base_url = 'https://digitalself.io/api_feed/exode/my_delivery_api.php'
    cards = requests.get(
        base_url,
        params={'account': player, 'filter': 'singleCards'},
        timeout=10,
    ).json()['elements']
    market_prices = [card['market_price'] for card in cards]
    elite_cards = [card for card in cards if card['is_elite']]

    packs = requests.get(
        base_url,
        params={'account': player, 'filter': 'packs'},
        timeout=10,
    ).json()['elements']
    pack_market_prices = [pack['market_price'] for pack in packs]

    total_value = sum(market_prices) + sum(pack_market_prices)
    embed = make_embed(
        title=player,
        description='**%s**' % fmt_usd(total_value))
    set_source(embed, 'Exode', 'https://exode.io')
    embed.add_field(
        name='Cards', value=fmt_amount(len(cards), 0), inline=True)
    embed.add_field(
        name='Elite', value=fmt_amount(len(elite_cards), 0), inline=True)
    embed.add_field(
        name='Packs', value=fmt_amount(len(packs), 0), inline=True)

    locked = len([card for card in cards if card.get('is_locked')])
    listed = len([card for card in cards if card.get('is_on_market')])
    if locked:
        embed.add_field(
            name='Locked', value=fmt_amount(locked, 0), inline=True)
    if listed:
        embed.add_field(
            name='Listed', value=fmt_amount(listed, 0), inline=True)
    return embed


RISING_STAR_URL = 'https://www.risingstargame.com/'


def build_rising_star_embed(player: str = ''):
    """Return a deprecation notice for the removed Rising Star stats API."""
    description = (
        'The public Rising Star stats API (`playerstats.asp`) was '
        'removed in the 2026 site rebuild and has no public '
        'replacement. `/rsplayer` is deprecated.\n\n'
        '%s' % md_link('Play Rising Star', RISING_STAR_URL)
    )
    if player:
        description += '\n\nRequested player: **%s**' % player
    return set_source(
        make_embed(
            title='Rising Star stats unavailable',
            description=description,
        ),
        'Rising Star',
        RISING_STAR_URL,
    )
