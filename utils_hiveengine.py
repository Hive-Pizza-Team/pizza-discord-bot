"""Utility helpers related to hive-engine."""
from datetime import datetime
from typing import Dict, List, Optional

import beem
from hiveengine.api import Api
from hiveengine.market import Market
from hiveengine.tokenobject import Token

from config import load_config
from utils_hive import get_hive_instance

_hiveengine_api: Optional[Api] = None
_market: Optional[Market] = None

_TOKENOMICS_THRESHOLDS = (
    20, 200, 1000, 3000, 5000, 10000, 100000, 1000000, 10000000, 100000000,
)


def get_hiveengine_instance() -> Api:
    global _hiveengine_api
    if _hiveengine_api is None:
        cfg = load_config()
        _hiveengine_api = Api(
            url=cfg.hive_engine_api_node,
            rpcurl=cfg.hive_engine_api_node_rpc,
        )
    return _hiveengine_api


def get_hiveengine_market_instance() -> Market:
    global _market
    if _market is None:
        _market = Market(
            api=get_hiveengine_instance(),
            blockchain_instance=get_hive_instance(),
        )
    return _market


def get_market_history(symbol: str,
                       market: Optional[Market] = None) -> List[Dict]:
    """Get market history for a Hive-Engine token."""
    if market is None:
        market = get_hiveengine_market_instance()
    order_count = 1000
    orders: List[Dict] = []
    while order_count == 1000:
        response = market.get_trades_history(
            symbol, limit=1000, offset=len(orders))
        order_count = len(response)
        orders += response

    return orders


def get_wallet_balances(account: str,
                        api: Optional[Api] = None) -> List[Dict]:
    """Get all Hive-Engine token balances for an account.

    Paginates past the API's 1000-row limit and handles the library quirk
    where Api.find() unwraps a single-element result list into a plain dict.
    """
    if api is None:
        api = get_hiveengine_instance()
    balance_count = 1000
    balances: List[Dict] = []
    while balance_count == 1000:
        response = api.find(
            "tokens", "balances",
            query={"account": account},
            limit=1000,
            offset=len(balances),
        )
        if isinstance(response, dict):
            # Api.find() unwraps a single-element list to a dict
            balances.append(response)
            balance_count = 1
        elif response:
            balances.extend(response)
            balance_count = len(response)
        else:
            balance_count = 0
    return balances


def get_token_holders(symbol: str,
                      api: Optional[Api] = None) -> List[Dict]:
    """Get a list of wallets holding a Hive-Engine token."""
    if api is None:
        api = get_hiveengine_instance()
    holder_count = 1000
    token_holders: List[Dict] = []
    token = Token(symbol, api=api)
    while holder_count == 1000:
        response = token.get_holder(offset=len(token_holders))
        holder_count = len(response)
        token_holders += response

    return token_holders


def get_he_token_balance(wallet: str, symbol: str) -> Dict[str, float]:
    """Return liquid/staked/delegation balances for one HE token."""
    results = get_hiveengine_instance().find_one(
        "tokens", "balances",
        query={"account": wallet, "symbol": symbol},
    )
    wallet_token_info = results[0] if results else None

    if not wallet_token_info:
        return {
            'balance': 0,
            'staked': 0,
            'delegation_in': 0,
            'delegation_out': 0,
        }

    return {
        'balance': float(wallet_token_info['balance']),
        'staked': float(wallet_token_info['stake']),
        'delegation_in': float(wallet_token_info['delegationsIn']),
        'delegation_out': float(wallet_token_info['delegationsOut']),
    }


def get_he_witness_rank(account: str) -> Optional[int]:
    """Return 1-based Hive-Engine witness rank, or None if not found."""
    results = get_hiveengine_instance().find(
        'witnesses', 'witnesses', query={})
    results = sorted(results, key=lambda a: float(
        a['approvalWeight']['$numberDecimal']), reverse=True)
    for result in results:
        if result['account'] == account:
            return results.index(result) + 1
    return None


def _holding(wallet: Dict) -> float:
    return float(wallet['balance']) + float(wallet['stake'])


def build_bals_embed(wallet: str):
    """Build first-10 HE balances embed. Raises if account does not exist."""
    from utils import make_embed

    beem.account.Account(wallet, blockchain_instance=get_hive_instance())

    wallet_token_info = get_wallet_balances(wallet)
    wallet_token_info.sort(key=lambda elem: float(
        elem['stake']) + float(elem['balance']), reverse=True)

    longest_symbol_len = 0
    for token in wallet_token_info:
        if len(token['symbol']) > longest_symbol_len:
            longest_symbol_len = len(token['symbol'])

    message_body = '```'
    message_body += 'SYMBOL'.ljust(longest_symbol_len, ' ') + \
        ' |  LIQUID  |  STAKED  | INCOMING | OUTGOING\n'

    rows = []
    for token in wallet_token_info:
        symbol = token['symbol']
        balance = float(token['balance'])
        staked = float(token['stake'])
        delegation_in = float(token['delegationsIn'])
        delegation_out = float(token['delegationsOut'])

        if balance + staked + delegation_in + delegation_out == 0.0:
            continue

        padded_symbol = symbol.ljust(longest_symbol_len, ' ')
        rows.append('%s |%10.3f|%10.3f|%10.3f|%9.3f\n' % (
            padded_symbol, balance, staked, delegation_in, delegation_out))

    for row in rows[0:10]:
        message_body += row

    message_body += '```'
    return make_embed(
        title='First 10 balances for @%s' % wallet,
        description=message_body)


def build_tokenomics_embed(symbol: str):
    """Build token distribution embed. Raises TokenDoesNotExists."""
    from utils import make_embed

    symbol = symbol.upper()
    wallets = get_token_holders(symbol)

    total_wallets = len([x for x in wallets if _holding(x) > 0])
    counts = [
        len([x for x in wallets if _holding(x) >= threshold])
        for threshold in _TOKENOMICS_THRESHOLDS
    ]

    message = '''```
%.4d wallets hold >            0 $%s
%.4d wallets hold >=          20 $%s
%.4d wallets hold >=         200 $%s
%.4d wallets hold >=       1,000 $%s
%.4d wallets hold >=       3,000 $%s
%.4d wallets hold >=       5,000 $%s
%.4d wallets hold >=      10,000 $%s
%.4d wallets hold >=     100,000 $%s
%.4d wallets hold >=   1,000,000 $%s
%.4d wallets hold >=  10,000,000 $%s
%.4d wallets hold >= 100,000,000 $%s
```''' % (
        total_wallets, symbol,
        counts[0], symbol,
        counts[1], symbol,
        counts[2], symbol,
        counts[3], symbol,
        counts[4], symbol,
        counts[5], symbol,
        counts[6], symbol,
        counts[7], symbol,
        counts[8], symbol,
        counts[9], symbol)

    return make_embed(
        title='$%s Token Distribution' % symbol,
        description=message)


def _top10_lines(accounts: List[Dict], key_fn) -> str:
    ranked = sorted(accounts, key=key_fn, reverse=True)[0:10]
    lines = ''
    for index, item in enumerate(ranked, start=1):
        lines += '%d. %s - %0.3f\n' % (
            index, item['account'], key_fn(item))
    return lines


def build_top10_embed(symbol: str):
    """Build top-10 holders embed. Raises TokenDoesNotExists."""
    from utils import make_embed

    accounts = get_token_holders(symbol)
    symbol = symbol.upper()
    embed = make_embed(title='Top 10 $%s Holders' % symbol)

    embed.add_field(
        name='Top 10 $%s Staked' % symbol,
        value=_top10_lines(accounts, lambda a: float(a['stake'])),
        inline=True)
    embed.add_field(
        name='Top 10 $%s Liquid' % symbol,
        value=_top10_lines(accounts, lambda a: float(a['balance'])),
        inline=True)
    embed.add_field(
        name='Top 10 $%s Total' % symbol,
        value=_top10_lines(
            accounts, lambda a: float(a['stake']) + float(a['balance'])),
        inline=True)
    return embed


def build_history_embed(symbol: str):
    """Build recent trades embed. Raises TokenDoesNotExists."""
    from utils import make_embed

    message = '```fix\n'
    for tx in get_market_history(symbol)[::-1][0:10]:
        message += '%0.4f @ %0.4f HIVE: %s -> %s\n' % (
            float(tx['quantity']), float(tx['price']),
            tx['seller'], tx['buyer'])
    message += '```'

    return make_embed(
        title='Latest 10 $%s Hive-Engine Transactions' % symbol,
        description=message)


def build_hewitness_embed(witnessname: str):
    """Build Hive-Engine witness info embed."""
    from utils import make_embed

    results = get_hiveengine_instance().find(
        'witnesses', 'witnesses', query={})
    results = sorted(results, key=lambda a: float(
        a['approvalWeight']['$numberDecimal']), reverse=True)

    embed = make_embed(
        title='Hive-Engine Witness info for @%s' % witnessname)

    if len(results) == 0:
        embed.add_field(
            name='Hive-Engine Witness %s' % witnessname,
            value='Not Found')
        return embed

    for result in results:
        if result['account'] != witnessname:
            continue

        embed.add_field(
            name='Rank', value=results.index(result) + 1, inline=True)
        result['approvalWeight'] = (
            result['approvalWeight']['$numberDecimal'])

        for key in result.keys():
            if key not in [
                    '_id', 'signingKey', 'IP', 'RPCPort', 'P2PPort']:
                embed.add_field(name=key, value=result[key], inline=True)

    return embed


def build_pools_embed(wallet: str):
    """Build DIESEL pool positions embed for a wallet."""
    from utils import make_embed

    results = get_hiveengine_instance().find(
        'marketpools', 'liquidityPositions',
        query={"account": "%s" % wallet})
    embed = make_embed(title='DIESEL Pool info for @%s' % wallet)

    for result in results:
        embed.add_field(
            name=result['tokenPair'],
            value='%0.3f shares' % float(result['shares']),
            inline=True)
    return embed


def build_pool_embed(pool: str):
    """Build DIESEL pool details embed."""
    from utils import make_embed

    pool = pool.upper()
    results = get_hiveengine_instance().find(
        'marketpools', 'pools',
        query={"tokenPair": {"$in": ["%s" % pool]}})

    embed = make_embed(title='DIESEL Pool info for %s' % pool)

    if len(results) == 0:
        embed.add_field(name='DIESEL Pool %s' % pool, value='Not Found')
        return embed

    result = results[0]
    for key in result.keys():
        if key not in ['_id', 'precision', 'creator']:
            embed.add_field(name=key, value=result[key], inline=True)

    results = get_hiveengine_instance().find(
        'marketpools', 'liquidityPositions',
        query={"tokenPair": {"$in": ["%s" % pool]}})
    results = sorted(results, key=lambda a: float(
        a['shares']), reverse=True)[0:13]
    for result in results:
        embed.add_field(
            name='LP: %s' % result['account'],
            value='%0.3f shares' % float(result['shares']),
            inline=True)
    embed.add_field(name='LP: ...', value='... shares', inline=True)
    return embed


def build_poolrewards_embed(pool: str):
    """Build DIESEL pool rewards embed."""
    from utils import make_embed

    pool = pool.upper()
    query = {"tokenPair": {"$in": ["%s" % pool]}}
    results = get_hiveengine_instance().find(
        'distribution', 'batches', query=query)

    embed = make_embed(title='DIESEL Pool Rewards for %s' % pool)

    if len(results) == 0:
        embed.add_field(name='DIESEL Pool %s' % pool, value='Not Found')
        return embed

    result = results[0]
    embed.add_field(name='Payouts', value=result['numTicks'], inline=True)
    embed.add_field(
        name='Payouts Remaining',
        value=result['numTicksLeft'], inline=True)
    embed.add_field(
        name='Last Payout Time',
        value='%s' % datetime.fromtimestamp(result['lastTickTime'] / 1000))

    for token in result['tokenBalances']:
        embed.add_field(
            name=token['symbol'],
            value='%0.3f' % float(token['quantity']),
            inline=True)
    return embed


def build_orderbook_embed(symbol: str, side: str):
    """Build buy or sell book embed. Raises TokenDoesNotExists.

    side must be 'buy' or 'sell'.
    """
    from utils import make_embed

    market = get_hiveengine_market_instance()
    if side == 'buy':
        book = market.get_buy_book(symbol=symbol, limit=1000)
        book = sorted(book, key=lambda a: float(a['price']), reverse=True)
        title = 'Buy Book for $%s (first 10 orders)' % symbol.upper()
    else:
        book = market.get_sell_book(symbol=symbol, limit=1000)
        book = sorted(book, key=lambda a: float(a['price']), reverse=False)
        title = 'Sell Book for $%s (first 10 orders)' % symbol.upper()

    book = book[0:10]
    embed = make_embed(title=title)
    for row in book:
        embed.add_field(
            value=row['account'],
            name='%0.3f @ %0.3f HIVE' % (
                float(row['quantity']), float(row['price'])),
            inline=False)
    return embed
