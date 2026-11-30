"""Utility helpers related to Hive blockchain."""
from typing import Any, Dict, Optional

import beem
from beem.witness import Witness, WitnessesRankedByVote

from config import load_config

_hive_instance = None


def get_hive_instance() -> Any:
    global _hive_instance
    if _hive_instance is None:
        cfg = load_config()
        _hive_instance = beem.Hive(node=list(cfg.hive_api_nodes))
        beem.instance.set_shared_blockchain_instance(_hive_instance)
    return _hive_instance


def get_hive_power_delegations(wallet: str,
                               hive: Optional[Any] = None) -> float:
    """Get a total of incoming HP delegation to wallet."""
    if hive is None:
        hive = get_hive_instance()
    acc = beem.account.Account(wallet, blockchain_instance=hive)

    incoming_delegations_total: float = 0

    delegations = acc.get_vesting_delegations()

    for delegation in delegations:
        vests = delegation['vesting_shares']
        hive_power = hive.vests_to_token_power(
            vests['amount']) / 10 ** vests['precision']
        incoming_delegations_total += hive_power

    return incoming_delegations_total


def get_hive_wallet_balances(wallet: str) -> Dict[str, float]:
    """Return liquid/staked/delegation balances for a Hive account."""
    acc = beem.account.Account(wallet)
    balance = acc.available_balances[0]
    staked = acc.get_token_power(only_own_vests=True)
    delegation_out = get_hive_power_delegations(wallet)
    delegation_in = acc.get_token_power() + delegation_out - staked
    return {
        'balance': balance,
        'staked': staked,
        'delegation_in': delegation_in,
        'delegation_out': delegation_out,
    }


def get_account_rc_pct(account: str) -> float:
    """Return current RC manabar percentage for an account."""
    acc = beem.account.Account(
        account, blockchain_instance=get_hive_instance())
    return float(acc.get_rc_manabar()['current_pct'])


def get_hive_witness_active_rank(account: str) -> int:
    """Return active rank among top 101 witnesses for an account."""
    active_rank = 0
    witnesses = WitnessesRankedByVote(
        limit=101, blockchain_instance=get_hive_instance())
    for w in witnesses:
        if w.is_active:
            active_rank += 1
        if w["owner"] == account:
            break
    return active_rank


_STATUS_ACCOUNTS = (
    'pizza.witness',
    'pizza-engine',
    'pizza-dlux',
    'pizza-rewards',
    'hive.pizza',
    'pizzabot',
    'badge-912244',
)


def build_status_embed(bot_user: str, guild_count: int):
    """Build the PizzaNet systems status embed."""
    from utils import fmt_amount, make_embed, md_link, peakd_account
    from utils_hiveengine import get_he_witness_rank

    embed = make_embed(
        title='Hive Pizza',
        description='Systems are operational.\nServing **%s** Discord guilds.'
                    % fmt_amount(guild_count, 0))
    embed.set_author(name=bot_user)

    for account in _STATUS_ACCOUNTS:
        current_pct = get_account_rc_pct(account)
        detail = '%.0f%%' % current_pct
        if account == 'pizza.witness':
            detail += ' · active rank %d' % (
                get_hive_witness_active_rank(account))
        if account == 'pizza-engine':
            he_witness_rank = get_he_witness_rank('pizza-engine')
            if he_witness_rank is not None:
                detail += ' · rank %d' % he_witness_rank
        embed.add_field(
            name=account,
            value='%s\n%s' % (
                detail, md_link('Profile', peakd_account(account))),
            inline=True)
    return embed


def get_latest_blog_link(name: str) -> str:
    """Return a PeakD link to the latest blog post, or an error string."""
    account = beem.account.Account(name)
    latest_blog = account.get_blog(0, 1)[0]

    if not latest_blog:
        return 'Blog not found'

    reply_identifier = '@%s/%s' % (
        latest_blog['author'], latest_blog['permlink'])
    return 'Latest post from @%s: https://peakd.com/%s' % (
        name, reply_identifier)


def build_witness_embed(witnessname: str):
    """Build a Hive witness info embed."""
    witnessname = witnessname.lower()
    witness = Witness(witnessname, blockchain_instance=get_hive_instance())

    witness_json = witness.json()
    witness_schedule = get_hive_instance().get_witness_schedule()
    config = get_hive_instance().get_config()
    if "VIRTUAL_SCHEDULE_LAP_LENGTH2" in config:
        lap_length = int(config["VIRTUAL_SCHEDULE_LAP_LENGTH2"])
    elif "HIVE_VIRTUAL_SCHEDULE_LAP_LENGTH2" in config:
        lap_length = int(config["HIVE_VIRTUAL_SCHEDULE_LAP_LENGTH2"])
    else:
        lap_length = int(config["STEEM_VIRTUAL_SCHEDULE_LAP_LENGTH2"])

    rank = 0
    active_rank = 0
    found = False
    witnesses = WitnessesRankedByVote(
        limit=101, blockchain_instance=get_hive_instance())
    vote_sum = witnesses.get_votes_sum()
    for w in witnesses:
        rank += 1
        if w.is_active:
            active_rank += 1
        if w["owner"] == witness["owner"]:
            found = True
            break

    virtual_time_to_block_num = int(
        witness_schedule["num_scheduled_witnesses"]) / (
            lap_length / (vote_sum + 1))

    virtual_diff = int(witness_json["virtual_scheduled_time"]) - \
        int(witness_schedule['current_virtual_time'])
    block_diff_est = virtual_diff * virtual_time_to_block_num
    est_time_to_next_block = ''
    if active_rank > 20:
        next_block_s = int(block_diff_est) * 3
        next_block_min = next_block_s / 60
        next_block_h = next_block_min / 60
        next_block_d = next_block_h / 24
        if next_block_d > 1:
            time_diff_est = "%.2f days" % next_block_d
        elif next_block_h > 1:
            time_diff_est = "%.2f hours" % next_block_h
        elif next_block_min > 1:
            time_diff_est = "%.2f minutes" % next_block_min
        else:
            time_diff_est = "%.2f seconds" % next_block_s
        est_time_to_next_block = time_diff_est

    from utils import make_embed, peakd_account, set_source

    headline = '**#%d** active' % active_rank if found else ''
    embed = make_embed(
        title=witnessname,
        description=headline)
    set_source(embed, 'Hive witness', peakd_account(witnessname))
    embed.add_field(
        name='Version', value=witness_json['running_version'], inline=True)
    embed.add_field(
        name='Missed', value='%s' % witness_json['total_missed'],
        inline=True)

    if est_time_to_next_block:
        embed.add_field(
            name='Next block', value=est_time_to_next_block, inline=True)

    if found:
        embed.add_field(name='Rank', value='%d' % rank, inline=True)
        embed.add_field(
            name='Active rank', value='%d' % active_rank, inline=True)

    return embed


def build_rc_embed(wallet: str):
    """Build a resource-credits status embed for a wallet."""
    from utils import (
        fmt_amount, fmt_pct, make_embed, mark_quoted, peakd_account,
        set_source,
    )

    rc = beem.rc.RC(hive_instance=get_hive_instance())
    comment_cost = rc.comment()
    vote_cost = rc.vote()
    json_cost = rc.custom_json()
    account_cost = rc.claim_account()

    acc = beem.account.Account(wallet, blockchain_instance=get_hive_instance())
    mana = acc.get_rc_manabar()['current_mana']

    possible_jsons = int(mana / json_cost)
    possible_votes = int(mana / vote_cost)
    possible_comments = int(mana / comment_cost)
    possible_accounts = int(mana / account_cost)

    current_pct = float(acc.get_rc_manabar()['current_pct'])
    embed = make_embed(
        title='Resource credits',
        description='**%s**' % fmt_pct(current_pct))
    set_source(embed, wallet, peakd_account(wallet))
    embed.add_field(
        name='Account claims', value=fmt_amount(possible_accounts, 0),
        inline=True)
    embed.add_field(
        name='Comments', value=fmt_amount(possible_comments, 0), inline=True)
    embed.add_field(
        name='Votes', value=fmt_amount(possible_votes, 0), inline=True)
    embed.add_field(
        name='Custom JSON', value=fmt_amount(possible_jsons, 0), inline=True)
    return mark_quoted(embed)
