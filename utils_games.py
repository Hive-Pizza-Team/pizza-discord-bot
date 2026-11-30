"""Helpers for game Discord commands (Splinterlands, Exode, Rising Star)."""
import requests

from utils import make_embed


def build_splinterlands_embed(player: str):
    """Fetch Splinterlands player details and return an embed."""
    profile = requests.get(
        'https://api2.splinterlands.com/players/details',
        params={'name': player},
        timeout=10,
    ).json()

    embed = make_embed(title='Splinterlands profile for %s:' % player)
    skip = {'guild', 'display_name', 'season_details', 'adv_msg_sent'}

    for key in profile.keys():
        if len(embed.fields) >= 25:
            break
        if key in skip:
            continue

        prettyname = key.replace('_', ' ').title()
        if len(prettyname) > 25:
            prettyname = prettyname[:22] + '..'
        prettyvalue = str(profile[key])
        if len(prettyvalue) > 25:
            prettyvalue = prettyvalue[:22] + '..'

        embed.add_field(name=prettyname, value=prettyvalue, inline=True)

    return embed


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

    embed = make_embed(title='Exode cards for %s:' % player)
    embed.add_field(name='Card count', value=len(cards), inline=True)
    embed.add_field(
        name='Elite card count', value=len(elite_cards), inline=True)
    embed.add_field(name='Packs count', value=len(packs), inline=True)
    embed.add_field(
        name='Total market value',
        value='$%0.3f' % (sum(market_prices) + sum(pack_market_prices)),
        inline=True)
    return embed


RISING_STAR_URL = 'https://www.risingstargame.com/'


def build_rising_star_embed(player: str = ''):
    """Return a deprecation notice for the removed Rising Star stats API."""
    embed = make_embed(
        title='Rising Star stats unavailable',
        description=(
            'The public Rising Star stats API (`playerstats.asp`) was '
            'removed in the 2026 site rebuild and has no public '
            'replacement. `/rsplayer` is deprecated.'
        ),
    )
    embed.add_field(
        name='Play Rising Star',
        value=RISING_STAR_URL,
        inline=False,
    )
    if player:
        embed.add_field(
            name='Requested player',
            value=player,
            inline=False,
        )
    return embed
