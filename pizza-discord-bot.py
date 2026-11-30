#!/usr/bin/env python3
"""Discord bot for Hive Pizza community."""
import beem
import discord
from discord import app_commands
from discord.ext import commands, tasks
import hiveengine
import json as json_lib
import logging
import os
from dotenv import load_dotenv
import random

import requests
import sys
import traceback

from typing import Literal, Optional


from config import load_config
from utils import (
    build_balance_embed,
    determine_native_token,
    get_coin_price,
    get_token_price_he_cg,
    make_embed,
)
from utils_games import (
    build_exode_cards_embed,
    build_rising_star_embed,
    build_splinterlands_embed,
)
from utils_hive import (
    build_rc_embed,
    build_witness_embed,
    get_account_rc_pct,
    get_hive_wallet_balances,
    get_hive_witness_active_rank,
    get_latest_blog_link,
)
from utils_hiveengine import (
    build_bals_embed,
    build_hewitness_embed,
    build_history_embed,
    build_orderbook_embed,
    build_pool_embed,
    build_poolrewards_embed,
    build_pools_embed,
    build_tokenomics_embed,
    build_top10_embed,
    get_he_token_balance,
    get_he_witness_rank,
)

load_dotenv()

logger = logging.getLogger(__name__)

# Load GIF data from external JSON file
_gif_data_path = os.path.join(os.path.dirname(__file__), 'data', 'gifs.json')
with open(_gif_data_path) as _f:
    GIF_DATA = json_lib.load(_f)

DEFAULT_TOKEN_NAME = 'PIZZA'
DEFAULT_DIESEL_POOL = 'PIZZA:ONEUP'
DEFAULT_GIF_CATEGORY = 'PIZZA'


async def update_bot_user_status(bot):
    """Update the bot's status."""
    # last_price = float(
    #     get_market_history(symbol=DEFAULT_TOKEN_NAME)[-1]['price'])
    last_price_usd = round(get_coin_price()[0], 3)

    # from datetime import datetime
    # date_obj = datetime.fromisoformat('2025-11-19T13:00:00+00:00')
    # now = datetime.now(date_obj.tzinfo)
    # delta = date_obj - now
    # days = delta.days
    # seconds_remaining = delta.seconds
    # hours = seconds_remaining // 3600
    # minutes = (seconds_remaining % 3600) // 60
    # seconds = (seconds_remaining % 60)

    if bot:
        # await bot.change_presence(
        #     activity=discord.Game(
        #         'HF28 ~ %dd %dh %dm %ds' % (days, hours, minutes, seconds)))
        await bot.change_presence(
            activity=discord.Game('HIVE ~ $%.3f' % last_price_usd))

intents = discord.Intents.default()
# intents.message_content = True
bot = commands.Bot(command_prefix="!!!",
                   intents=intents)


class PizzaCog(commands.Cog):
    """This is a cog to peridiocally update the bot status."""

    def __init__(self, bot):
        """Constructor."""
        self.price_check.start()
        self.bot = bot

    def cog_unload(self):
        """Stop the task loop on shutdown."""
        self.price_check.cancel()

    @tasks.loop(minutes=16.0)
    async def price_check(self):
        """Task to run every N execution."""
        if self.bot.user:
            await update_bot_user_status(self.bot)


# Bot commands
@bot.tree.command(name="bal", description="Print Hive-Engine wallet balances.")
@app_commands.describe(
    wallet='Hive wallet name, i.e. hive.pizza.',
    symbol='Hive-Engine token symbol, i.e. PIZZA.',
)
async def bal(ctx: discord.Interaction, wallet: str, symbol: str = ''):
    """<wallet> <symbol> : Print Hive-Engine wallet balances."""
    if not symbol:
        symbol = determine_native_token(ctx, DEFAULT_TOKEN_NAME)

    symbol = symbol.upper()
    wallet = wallet.lower()

    if symbol.lower() == 'hive':
        balances = get_hive_wallet_balances(wallet)
    else:
        balances = get_he_token_balance(wallet, symbol)

    embed = build_balance_embed(wallet, symbol, balances)
    await ctx.response.send_message(embed=embed)


@bot.tree.command(
    name="bals", description="Print Hive-Engine wallet balances.")
@app_commands.describe(
    wallet='Hive wallet name, i.e. hive.pizza.'
)
async def bals(ctx: discord.Interaction, wallet: str):
    """<wallet>: Print Hive-Engine wallet balances."""
    wallet = wallet.lower()
    try:
        embed = build_bals_embed(wallet)
    except beem.exceptions.AccountDoesNotExistsException:
        await ctx.response.send_message('Error: the wallet doesnt exist.')
        return

    await ctx.response.send_message(embed=embed)


@bot.tree.command(
    name="price",
    description="Print Hive-Engine / CoinGecko market price info.")
@app_commands.describe(
    symbol='Hive-Engine token symbol, i.e. PIZZA.',
)
async def price(ctx: discord.Interaction, symbol: str = ''):
    """<symbol> : Print Hive-Engine / CoinGecko market price info."""
    if not symbol:
        symbol = determine_native_token(ctx, DEFAULT_TOKEN_NAME)

    embed = get_token_price_he_cg(symbol)

    await ctx.response.send_message(embed=embed)


@bot.tree.command(name="gif", description="Show a gif!")
@app_commands.describe(
    category="name of a gif category"
)
async def gif(ctx: discord.Interaction, category: str = ''):
    """Drop a random GIF! Or choose a category of gifs."""

    if category:
        gif_set = GIF_DATA.get(category.lower(), GIF_DATA['pizza'])
    else:
        gif_set = GIF_DATA['pizza']

    gif_url = random.choice(gif_set)
    await ctx.response.send_message(gif_url)


@bot.tree.command(name="info", description="Print Hive.Pizza project link.")
async def info(ctx: discord.Interaction):
    """Print Hive.Pizza project link."""
    response = '''Learn more about $PIZZA @ https://hive.pizza'''
    await ctx.response.send_message(response)


@bot.tree.command(
    name="tokenomics",
    description="Print Hive-Engine token distribution info.")
@app_commands.describe(
    symbol="Hive-Engine token symbol. i.e. PIZZA."
)
async def tokenomics(ctx: discord.Interaction, symbol: str = ''):
    """<symbol> : Print Hive-Engine token distribution info."""
    await ctx.response.send_message("... thinking ...")

    if not symbol:
        symbol = determine_native_token(ctx, DEFAULT_TOKEN_NAME)

    try:
        embed = build_tokenomics_embed(symbol)
    except hiveengine.exceptions.TokenDoesNotExists:
        await ctx.edit_original_response(
            'Error: the Hive-Engine token symbol does not exist.')
        return

    await ctx.edit_original_response(embed=embed)


@bot.tree.command(
    name="top10",
    description="Print Hive-Engine token rich list top 10.")
@app_commands.describe(
    symbol="Hive-Engine token symbol. i.e. PIZZA."
)
async def top10(ctx: discord.Interaction, symbol: str = ''):
    """<symbol> : Print Hive-Engine token rich list top 10."""
    await ctx.response.send_message("... thinking ...")

    if not symbol:
        symbol = determine_native_token(ctx, DEFAULT_TOKEN_NAME)

    try:
        embed = build_top10_embed(symbol)
    except hiveengine.exceptions.TokenDoesNotExists:
        await ctx.edit_original_response(
            'Error: the Hive-Engine token symbol does not exist.')
        return

    await ctx.edit_original_response(embed=embed)


@bot.tree.command(
    name="history",
    description="Print Hive-Engine market trade history.")
@app_commands.describe(
    symbol="Hive-Engine token symbol. i.e. PIZZA."
)
async def history(ctx: discord.Interaction, symbol: str = ''):
    """<symbol> : Print recent Hive-Engine token trade history."""
    if symbol == '':
        symbol = determine_native_token(ctx, DEFAULT_TOKEN_NAME)

    try:
        embed = build_history_embed(symbol)
    except hiveengine.exceptions.TokenDoesNotExists:
        await ctx.response.send_message(
            'Error: the Hive-Engine token symbol does not exist.')
        return

    await ctx.response.send_message(embed=embed)


@bot.tree.command(name="witness", description="Print Hive Witness Info.")
@app_commands.describe(
    witnessname="Name of Hive witness."
)
async def witness(
        ctx: discord.Interaction,
        witnessname: str = 'pizza.witness'):
    """<witness name>: Print Hive Witness Info."""
    embed = build_witness_embed(witnessname)
    await ctx.response.send_message(embed=embed)


@bot.tree.command(
    name="hewitness", description="Print Hive-Engine Witness Info.")
@app_commands.describe(
    witnessname="Name of Hive-Engine witness"
)
async def hewitness(
        ctx: discord.Interaction,
        witnessname: str = 'pizza-engine'):
    """<witness name>: Print Hive-Engine Witness Info."""
    embed = build_hewitness_embed(witnessname)
    await ctx.response.send_message(embed=embed)


@bot.tree.command(
    name="pools",
    description="Check Hive-Engine DIESEL Pool Balances for Wallet.")
@app_commands.describe(
    wallet="Hive wallet name, i.e. hive.pizza."
)
async def pools(ctx: discord.Interaction, wallet: str):
    """<wallet>: Check Hive-Engine DIESEL Pool Balances for Wallet."""
    embed = build_pools_embed(wallet)
    await ctx.response.send_message(embed=embed)


@bot.tree.command(
    name="pool",
    description="Check Hive-Engine DIESEL Pool Info.")
@app_commands.describe(
    pool="Pool symbol pair, i.e. SWAP.HIVE:PIZZA"
)
async def pool(ctx: discord.Interaction, pool: str = DEFAULT_DIESEL_POOL):
    """<pool>: Check Hive-Engine DIESEL Pool Info."""
    embed = build_pool_embed(pool)
    await ctx.response.send_message(embed=embed)


@bot.tree.command(
    name="poolrewards",
    description="Check Hive-Engine DIESEL Pool Rewards Info.")
@app_commands.describe(
    pool="Pool symbol pair, i.e. SWAP.HIVE:PIZZA"
)
async def poolrewards(
        ctx: discord.Interaction,
        pool: str = DEFAULT_DIESEL_POOL):
    """<pool>: Check Hive-Engine DIESEL Pool Rewards Info."""
    embed = build_poolrewards_embed(pool)
    await ctx.response.send_message(embed=embed)


@bot.tree.command(
    name="buybook",
    description="Check Hive-Engine buy book for token.")
@app_commands.describe(
    symbol="Hive-Engine token symbol. i.e. PIZZA."
)
async def buybook(ctx: discord.Interaction, symbol: str = ''):
    """<symbol>: Check Hive-Engine buy book for token."""
    if not symbol:
        symbol = determine_native_token(ctx, DEFAULT_TOKEN_NAME)

    try:
        embed = build_orderbook_embed(symbol, 'buy')
    except hiveengine.exceptions.TokenDoesNotExists:
        await ctx.response.send_message(
            'Error: the Hive-Engine token symbol does not exist.')
        return

    await ctx.response.send_message(embed=embed)


@bot.tree.command(
    name="sellbook",
    description="Check Hive-Engine sell book for token.")
@app_commands.describe(
    symbol="Hive-Engine token symbol. i.e. PIZZA."
)
async def sellbook(ctx: discord.Interaction, symbol: str = ''):
    """<symbol>: Check Hive-Engine sell book for token."""
    if not symbol:
        symbol = determine_native_token(ctx, DEFAULT_TOKEN_NAME)

    try:
        embed = build_orderbook_embed(symbol, 'sell')
    except hiveengine.exceptions.TokenDoesNotExists:
        await ctx.response.send_message(
            'Error: the Hive-Engine token symbol does not exist.')
        return

    await ctx.response.send_message(embed=embed)


@bot.tree.command(
    name="slplayer",
    description="Fetch Splinterlands info for player.")
@app_commands.describe(
    player="Name of player, status, timer."
)
async def sl(ctx: discord.Interaction, player: str):
    embed = build_splinterlands_embed(player)
    await ctx.response.send_message(embed=embed)


@bot.tree.command(
    name="exodecards",
    description="Get a player's Exode card collection info.")
@app_commands.describe(
    player="Name of player, i.e. thebeardflex."
)
async def exodecards(ctx: discord.Interaction, player: str):
    """<player>: Get a player's Exode card collection info."""
    embed = build_exode_cards_embed(player)
    await ctx.response.send_message(embed=embed)


@bot.tree.command(
    name="rsplayer", description="Check Rising Star Player Stats.")
@app_commands.describe(
    player="Name of player, i.e. thebeardflex."
)
async def rsplayer(ctx: discord.Interaction, player: str):
    """<player>: Check Rising Star Player Stats."""
    embed = build_rising_star_embed(player)
    if embed is None:
        await ctx.response.send_message(
            'Error: unable to fetch risingstar data.')
        return

    await ctx.response.send_message(embed=embed)


@bot.tree.command(
    name="links"

@bot.tree.command(
    name="links",
    description="Use these links to support Hive.Pizza.")
async def links(ctx: discord.Interaction):
    """Use these links to support Hive.Pizza."""
    embed = make_embed(
        title='Hive.Pizza links',
        description='Please consider supporting Hive.Pizza '
                    'by using these referral links.')
    embed.add_field(name='Hive Signup (1)',
                    value='https://hive.pizza/hiveonboard', inline=False)
    embed.add_field(name='Hive Signup (2)',
                    value='https://hive.pizza/ecency', inline=False)
    embed.add_field(
        name='dCrops', value='https://hive.pizza/dcrops', inline=False)
    embed.add_field(
        name='Exode', value='https://hive.pizza/exode', inline=False)
    embed.add_field(name='NFTShowroom',
                    value='https://hive.pizza/nftshowroom', inline=False)
    embed.add_field(name='Rising Star',
                    value='https://hive.pizza/risingstar', inline=False)
    embed.add_field(name='Splinterlands',
                    value='https://hive.pizza/splinterlands', inline=False)
    embed.add_field(name='Terracore',
                    value='https://hive.pizza/terracore', inline=False)

    await ctx.response.send_message(embed=embed)


@bot.tree.command(
    name="rc",
    description="Show Hive resource credits status for wallet.")
@app_commands.describe(
    wallet="name of wallet"
)
async def rc(ctx: commands.Context, wallet: str):
    """Print Hive resource credits info for wallet."""
    embed = build_rc_embed(wallet)
    await ctx.response.send_message(embed=embed)


@bot.tree.command(name="status", description="Print bot's status information.")
async def status(ctx: discord.Interaction):
    """Print bot's status information."""

    accounts = ['pizza.witness', 'pizza-engine']
    accounts += ['pizza-dlux', 'pizza-rewards', 'hive.pizza', 'pizzabot']
    accounts += ['badge-912244']

    embed = make_embed(
        title='Hive Pizza Systems Status',
        description='PizzaNet Systems are Operational. '
                    ':green_circle:')

    embed.add_field(name=bot.user, value='Serving %d Discord guilds.\n' % (
        len(bot.guilds)), inline=False)

    for account in accounts:
        current_pct = get_account_rc_pct(account)
        extra_info = ''

        if account == 'pizza.witness':
            extra_info = ' | Active Rank %d' % get_hive_witness_active_rank(
                account)

        if account == 'pizza-engine':
            he_witness_rank = get_he_witness_rank('pizza-engine')
            if he_witness_rank is not None:
                extra_info = ' | Rank %d' % he_witness_rank

        embed.add_field(name=account, value=':battery: %d%%%s' %
                        (current_pct, extra_info), inline=True)

    await ctx.response.send_message(embed=embed)


@bot.tree.command(name="blog", description="Link to latest post from blog.")
@app_commands.describe(
    name="Hive blog name, i.e. hive.pizza."
)
async def blog(ctx: discord.Interaction, name: str):
    """<name> : Link to last post from blog."""
    await ctx.response.send_message(get_latest_blog_link(name))


@bot.tree.command(name="search", description="Search for Hive content.")
@app_commands.describe(
    query="Search query",
    sort="How to filter search results."
)
async def search(
        ctx: discord.Interaction,
        query: str,
        sort: str = 'relevance'):
    """Search for Hive content."""
    HIVESEARCHER_URL = 'https://api.hivesearcher.com/search'
    cfg = load_config()

    headers = {'Authorization': cfg.hivesearcher_api_key}

    response = requests.post(
        HIVESEARCHER_URL,
        json={"q": query, "sort": sort},
        headers=headers,
        timeout=10,
    ).json()
    results = response['results']

    embed = make_embed(
        title='Hive Content Search Results from HiveSearcher',
        description='Showing 10 results for %s, sorted by %s\n'
                    % (query, sort))
    for result in results[0:10]:
        if result['title']:
            message = 'by %s. <https://peakd.com/@%s/%s>\n' % (
                result['author'], result['author'], result['permlink'])
            embed.add_field(name='%d. %s' % (results.index(
                result), result['title']), value=message, inline=False)
        else:
            message = 'by %s. <https://peakd.com/@%s/%s>\n' % (
                result['author'], result['author'], result['permlink'])
            embed.add_field(name='%d. %s' % (results.index(
                result), 'Comment'), value=message, inline=False)

    await ctx.response.send_message(embed=embed)


@bot.command()
@commands.is_owner()
async def sync(
        ctx: commands.Context,
        guilds: commands.Greedy[discord.Object],
        spec: Optional[Literal["~", "*", "^"]] = None) -> None:
    if not guilds:
        if spec == "~":
            synced = await ctx.bot.tree.sync(guild=ctx.guild)
        elif spec == "*":
            ctx.bot.tree.copy_global_to(guild=ctx.guild)
            synced = await ctx.bot.tree.sync(guild=ctx.guild)
        elif spec == "^":
            ctx.bot.tree.clear_commands(guild=ctx.guild)
            await ctx.bot.tree.sync(guild=ctx.guild)
            synced = []
        else:
            synced = await ctx.bot.tree.sync()
        where = (
            'globally' if spec is None else 'to the current guild.')
        await ctx.send(f"Synced {len(synced)} commands {where}")
        return

    ret = 0
    for guild in guilds:
        try:
            await ctx.bot.tree.sync(guild=guild)
        except discord.HTTPException:
            pass
        else:
            ret += 1
    await ctx.send(f"Synced the tree to {ret}/{len(guilds)}.")


@bot.tree.error
async def on_app_command_error(
        interaction: discord.Interaction,
        error: app_commands.AppCommandError):
    """Handle unhandled slash command errors."""
    try:
        if interaction.response.is_done():
            await interaction.followup.send(
                "An error occurred. Please try again later.",
                ephemeral=True)
        else:
            await interaction.response.send_message(
                "An error occurred. Please try again later.",
                ephemeral=True)
    except discord.HTTPException:
        pass
    traceback.print_exception(
        type(error), error, error.__traceback__, file=sys.stderr)


@bot.event
async def on_command_error(ctx: discord.Interaction, error: Exception):
    """Print out exception for debugging."""
    if isinstance(error, commands.CommandNotFound):
        traceback.print_exception(
            type(error), error, error.__traceback__, file=sys.stderr)


@bot.event
async def on_ready():
    """Event handler for bot comnnection."""
    logger.info('%s has connected to Discord!', bot.user)
    logger.info('Serving %d Discord guilds.', len(bot.guilds))
    await update_bot_user_status(bot)

    PizzaCog(bot)

    # bot.tree.clear_commands(guild=None, type=None)
    # await bot.tree.sync()
    # await bot.tree.sync(guild=None)

    await bot.tree.sync(guild=None)


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(name)s %(levelname)s %(message)s')
    cfg = load_config()
    bot.run(cfg.discord_token)
