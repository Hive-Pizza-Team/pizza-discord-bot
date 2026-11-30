#!/usr/bin/env python3
"""Discord bot for Hive Pizza community."""
import json as json_lib
import logging
import os
import random
import sys
import traceback
from typing import Literal, Optional

import beem
import discord
import hiveengine
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

from config import (
    COMMAND_PREFIX,
    DEFAULT_DIESEL_POOL,
    DEFAULT_GIF_CATEGORY,
    DEFAULT_TOKEN_NAME,
    load_config,
)
from cog_status import PizzaCog, update_bot_user_status
from utils import (
    build_balance_embed,
    build_links_embed,
    determine_native_token,
    get_token_price_he_cg,
)
from utils_content import build_search_embed
from utils_games import (
    build_exode_cards_embed,
    build_rising_star_embed,
    build_splinterlands_embed,
)
from utils_hive import (
    build_rc_embed,
    build_status_embed,
    build_witness_embed,
    get_hive_wallet_balances,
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
)

load_dotenv()

logger = logging.getLogger(__name__)

# Load GIF data from external JSON file
_gif_data_path = os.path.join(os.path.dirname(__file__), 'data', 'gifs.json')
with open(_gif_data_path) as _f:
    GIF_DATA = json_lib.load(_f)

intents = discord.Intents.default()
bot = commands.Bot(command_prefix=COMMAND_PREFIX,
                   intents=intents)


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
        gif_set = GIF_DATA.get(
            category.lower(), GIF_DATA[DEFAULT_GIF_CATEGORY])
    else:
        gif_set = GIF_DATA[DEFAULT_GIF_CATEGORY]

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
    name="rsplayer",
    description="Deprecated: Rising Star public stats API is offline.")
@app_commands.describe(
    player="Ignored; kept for compatibility."
)
async def rsplayer(ctx: discord.Interaction, player: str = ''):
    """Deprecated: Rising Star public stats API is offline."""
    await ctx.response.send_message(
        embed=build_rising_star_embed(player))


@bot.tree.command(
    name="links",
    description="Use these links to support Hive.Pizza.")
async def links(ctx: discord.Interaction):
    """Use these links to support Hive.Pizza."""
    await ctx.response.send_message(embed=build_links_embed())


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
    await ctx.response.send_message(embed=build_status_embed(
        bot.user, len(bot.guilds)))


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
    await ctx.response.send_message(
        embed=build_search_embed(query, sort))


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

    await bot.tree.sync(guild=None)


if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(name)s %(levelname)s %(message)s')
    cfg = load_config()
    bot.run(cfg.discord_token)
