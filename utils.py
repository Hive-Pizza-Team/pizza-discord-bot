"""Utility helpers for the pizza discord bot."""
import logging
from datetime import datetime, timezone
from typing import Dict, Optional, Tuple

from discord import Embed, Interaction
from pycoingecko import CoinGeckoAPI
import hiveengine
from hiveengine.tokenobject import Token
from utils_hiveengine import (
    get_hiveengine_instance,
    get_hiveengine_market_instance,
    get_market_history,
)
from utils_hive import get_hive_instance
import requests

logger = logging.getLogger(__name__)

# Discord guild IDs. Server names change; these do not.
GUILD_DEFAULT_SYMBOLS: Dict[int, str] = {
    689265414714163208: 'HIVE',       # Hive Blockchain (formerly Hive)
    687226016128696341: 'STARBITS',   # Rising Star Game
    975747909029093417: 'ONEUP',      # The Cartel
}

BRAND_COLOR = 0xf3722c
FOOTER_TEXT = 'by hive.pizza team'
FOOTER_ICON = (
    'https://hive.pizza/wp-content/uploads/2022/01/'
    'cropped-officialpizzalogo1-32x32.png')


def make_embed(title: str = '', description: str = '',
               color: Optional[int] = None) -> Embed:
    """Create an Embed with consistent branding."""
    embed = Embed(
        title=title,
        description=description,
        color=color or BRAND_COLOR,
    )
    embed.set_footer(text=FOOTER_TEXT, icon_url=FOOTER_ICON)
    return embed


def mark_quoted(embed: Embed) -> Embed:
    """Stamp an embed with the time the quote was fetched."""
    embed.timestamp = datetime.now(timezone.utc)
    return embed


def fmt_amount(value, decimals: int = 3) -> str:
    """Format a token amount with thousands separators."""
    return '{:,.{decimals}f}'.format(float(value), decimals=decimals)


def fmt_usd(value) -> str:
    """Format a dollar price. Small prices keep five decimals."""
    number = float(value)
    decimals = 2 if abs(number) >= 1 else 5
    return '$%s' % fmt_amount(number, decimals)


def fmt_pct(value, decimals: int = 1) -> str:
    """Format a percentage."""
    return '%s%%' % fmt_amount(value, decimals)


def fmt_signed_pct(value) -> str:
    """Format a signed percentage change."""
    return '%+.2f%%' % float(value)


def peakd_account(name: str) -> str:
    """Return the PeakD profile URL for a Hive account."""
    return 'https://peakd.com/@%s' % name


def md_link(label: str, url: str) -> str:
    """Return a Discord markdown link."""
    return '[%s](%s)' % (label, url)


def set_source(embed: Embed, name: str, url: str) -> Embed:
    """Point the title and author at the same page."""
    embed.url = url
    embed.set_author(name=name, url=url, icon_url=FOOTER_ICON)
    return embed


_REFERRAL_LINKS = (
    ('Hive Signup (1)', 'https://hive.pizza/hiveonboard'),
    ('Hive Signup (2)', 'https://hive.pizza/ecency'),
    ('dCrops', 'https://hive.pizza/dcrops'),
    ('Exode', 'https://hive.pizza/exode'),
    ('NFTShowroom', 'https://hive.pizza/nftshowroom'),
    ('Rising Star', 'https://hive.pizza/risingstar'),
    ('Splinterlands', 'https://hive.pizza/splinterlands'),
    ('Terracore', 'https://hive.pizza/terracore'),
)


def build_links_embed() -> Embed:
    """Build the Hive.Pizza referral-links embed."""
    lines = '\n'.join(
        '- %s' % md_link(name, url) for name, url in _REFERRAL_LINKS)
    return set_source(
        make_embed(
            title='Hive.Pizza',
            description='\n\n'.join((
                'Support the project with these referral links.',
                lines,
            )),
        ),
        'hive.pizza',
        'https://hive.pizza',
    )


def build_balance_embed(wallet: str, symbol: str,
                        balances: Dict[str, float]) -> Embed:
    """Build a Liquid/Staked/Delegation balance embed."""
    balance = balances['balance']
    staked = balances['staked']
    delegation_in = balances['delegation_in']
    delegation_out = balances['delegation_out']

    total = balance + staked + delegation_in - delegation_out
    embed = make_embed(
        title='$%s' % symbol,
        description='**%s**' % fmt_amount(total))
    set_source(embed, wallet, peakd_account(wallet))
    embed.add_field(name='Liquid', value=fmt_amount(balance), inline=True)
    embed.add_field(name='Staked', value=fmt_amount(staked), inline=True)
    embed.add_field(name='Total', value=fmt_amount(total), inline=True)

    if delegation_in > 0:
        embed.add_field(
            name='Incoming', value=fmt_amount(delegation_in), inline=True)
    if delegation_out > 0:
        embed.add_field(
            name='Outgoing', value=fmt_amount(delegation_out), inline=True)
    return embed


def determine_native_token(ctx: Interaction,
                           default_token_name: str) -> str:
    """Return the default token symbol for this Discord server.

    Matched by guild ID so a rename does not change the symbol.
    """
    guild_id = getattr(ctx, 'guild_id', None)
    if guild_id is None:
        guild = getattr(ctx, 'guild', None)
        guild_id = getattr(guild, 'id', None) if guild is not None else None
    if guild_id is None:
        return default_token_name
    try:
        guild_id = int(guild_id)
    except (TypeError, ValueError):
        return default_token_name
    return GUILD_DEFAULT_SYMBOLS.get(guild_id, default_token_name)


def normalize_ticker(coin: str) -> str:
    """Strip surrounding whitespace and any leading $ from a ticker."""
    return coin.strip().lstrip('$').strip()


def get_token_price_he_cg(coin: str) -> Embed:
    """Get prices of token from Hive-Engine or CoinGecko."""
    coin = normalize_ticker(coin).lower()

    if coin == 'eth':
        coin = 'ethereum'
    elif coin == 'btc':
        coin = 'bitcoin'
    elif coin == 'cro':
        coin = 'crypto-com-chain'
    elif coin == 'polygon' or coin == 'matic':
        coin = 'matic-network'
    elif coin == 'hbd':
        coin = 'hive_dollar'

    found_in_hiveengine = False
    try:
        if coin == 'hive':
            raise hiveengine.exceptions.TokenDoesNotExists(
                'skip HE query to avoid empty response')

        Token(coin, api=get_hiveengine_instance())
        found_in_hiveengine = True
        hive_usd = get_coin_price()[0]

        last_price = 0.0
        lowest_asking_price = 0.0
        highest_bidding_price = 0.0

        trade_history = get_market_history(symbol=coin)
        if trade_history:
            last_price = float(trade_history[-1]['price'])
        last_usd = last_price * hive_usd

        sell_book = get_hiveengine_market_instance().get_sell_book(
            symbol=coin, limit=1000)
        sell_book = sorted(sell_book, key=lambda a: float(
            a['price']), reverse=False)
        if sell_book:
            lowest_asking_price = float(sell_book[0]['price'])
        ask_usd = lowest_asking_price * hive_usd

        buy_book = get_hiveengine_market_instance().get_buy_book(
            symbol=coin, limit=1000)
        buy_book = sorted(buy_book, key=lambda a: float(
            a['price']), reverse=True)
        if buy_book:
            highest_bidding_price = float(buy_book[0]['price'])
        bid_usd = highest_bidding_price * hive_usd

        url = 'https://history.hive-engine.com/marketHistory'
        volume_data = requests.get(
            url,
            params={'symbol': coin.upper()},
            timeout=10,
        ).json()
        volume = volume_data[0]
        volume_str = '%s %s · %s HIVE' % (
            fmt_amount(volume['volumeToken']),
            volume['symbol'],
            fmt_amount(volume['volumeHive']),
        )

        symbol = coin.upper()
        trade_url = 'https://tribaldex.com/trade/%s' % symbol
        embed = make_embed(
            title='$%s' % symbol,
            description='**%s**' % fmt_usd(last_usd))
        set_source(embed, 'Hive-Engine', trade_url)
        embed.add_field(
            name='Last',
            value='%s · %s' % (fmt_amount(last_price, 5), fmt_usd(last_usd)),
            inline=True)
        embed.add_field(
            name='Ask',
            value='%s · %s' % (
                fmt_amount(lowest_asking_price, 5), fmt_usd(ask_usd)),
            inline=True)
        embed.add_field(
            name='Bid',
            value='%s · %s' % (
                fmt_amount(highest_bidding_price, 5), fmt_usd(bid_usd)),
            inline=True)
        embed.add_field(name='Volume', value=volume_str, inline=False)
        return mark_quoted(embed)

    except hiveengine.exceptions.TokenDoesNotExists:
        pass

    if not found_in_hiveengine:
        price, daily_change, daily_volume = get_coin_price(coin)

        symbol = coin.upper()
        if int(price) == -1:
            embed = make_embed(
                title='$%s' % symbol,
                description='Failed to find coin or token called $%s' % coin)
            return embed

        embed = make_embed(
            title='$%s' % symbol,
            description='**%s**' % fmt_usd(price))
        set_source(embed, 'CoinGecko', 'https://www.coingecko.com')
        embed.add_field(
            name='24h change', value=fmt_signed_pct(daily_change),
            inline=True)
        embed.add_field(
            name='24h volume', value=fmt_usd(daily_volume), inline=True)

        if coin == 'hive_dollar':
            internal = get_hive_internal_hbd_price()
            if internal:
                hbd_per_hive = 1.0 / internal['hbd_hive_price']
                hbd_usd = hbd_per_hive * internal['feed_price']
                embed.add_field(
                    name='Hive internal',
                    value=fmt_usd(hbd_usd),
                    inline=True)

        return mark_quoted(embed)


def get_hive_internal_hbd_price() -> Optional[Dict[str, float]]:
    """Get HBD price info from the Hive internal market."""
    try:
        from beem.market import Market
        hive = get_hive_instance()
        m = Market(blockchain_instance=hive)
        ticker = m.ticker()
        hbd_hive_price = float(ticker['latest'])
        feed_price = float(hive.get_median_price())
        return {
            'hbd_hive_price': hbd_hive_price,
            'feed_price': feed_price,
        }
    except Exception as e:
        logger.error('Error getting internal HBD price: %s', e)
        return None


def get_coin_price(
    coin: str = 'hive',
) -> Tuple[float, float, float]:
    """Call into CoinGecko to get price of coins i.e. HIVE."""
    coingecko = CoinGeckoAPI()
    try:
        response = coingecko.get_price(
            ids=coin, vs_currencies='usd',
            include_24hr_change='true',
            include_24hr_vol='true')
    except UnboundLocalError:
        logger.error('Error calling CoinGeckoAPI for %s price', coin)
        return (-1, -1, -1)

    if coin not in response.keys():
        logger.error('Error calling CoinGeckoAPI for %s price', coin)
        return (-1, -1, -1)

    subresponse = response[coin]
    if 'usd' not in subresponse.keys():
        logger.error(
            'Error calling CoinGeckoAPI for %s price (missing usd)',
            coin)
        return (-1, -1, -1)

    return (
        float(subresponse['usd']),
        float(subresponse['usd_24h_change']),
        float(subresponse['usd_24h_vol']),
    )
