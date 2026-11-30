"""Background task that refreshes the bot's Discord presence."""
import discord
from discord.ext import commands, tasks

from config import STATUS_REFRESH_MINUTES
from utils import get_coin_price


async def update_bot_user_status(bot):
    """Set the bot presence to the current Hive USD price."""
    last_price_usd = round(get_coin_price()[0], 3)

    if bot:
        await bot.change_presence(
            activity=discord.Game('HIVE ~ $%.3f' % last_price_usd))


class PizzaCog(commands.Cog):
    """Periodically update the bot status."""

    def __init__(self, bot):
        """Start the price check loop."""
        self.price_check.start()
        self.bot = bot

    def cog_unload(self):
        """Stop the task loop on shutdown."""
        self.price_check.cancel()

    @tasks.loop(minutes=STATUS_REFRESH_MINUTES)
    async def price_check(self):
        """Refresh presence on each loop tick."""
        if self.bot.user:
            await update_bot_user_status(self.bot)
