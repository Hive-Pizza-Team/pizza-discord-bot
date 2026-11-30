"""Tests for the status cog."""
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from cog_status import PizzaCog, update_bot_user_status


@pytest.mark.asyncio
async def test_update_sets_presence():
    bot = AsyncMock()
    with patch('cog_status.get_coin_price', return_value=(1.5, 0, 0)):
        await update_bot_user_status(bot)
    activity = bot.change_presence.await_args.kwargs['activity']
    assert activity.name == 'HIVE ~ $1.500'


@pytest.mark.asyncio
async def test_update_skips_missing_bot():
    with patch('cog_status.get_coin_price', return_value=(1.0, 0, 0)):
        await update_bot_user_status(None)


@pytest.mark.asyncio
async def test_price_check_when_ready():
    cog = PizzaCog.__new__(PizzaCog)
    cog.bot = MagicMock()
    cog.bot.user = object()
    with patch(
            'cog_status.update_bot_user_status',
            new_callable=AsyncMock) as update:
        await PizzaCog.price_check.coro(cog)
    update.assert_awaited_once_with(cog.bot)


@pytest.mark.asyncio
async def test_price_check_before_login():
    cog = PizzaCog.__new__(PizzaCog)
    cog.bot = MagicMock()
    cog.bot.user = None
    with patch(
            'cog_status.update_bot_user_status',
            new_callable=AsyncMock) as update:
        await PizzaCog.price_check.coro(cog)
    update.assert_not_awaited()


def test_init_starts_loop():
    bot = MagicMock()
    with patch('discord.ext.tasks.Loop.start') as start:
        cog = PizzaCog(bot)
    start.assert_called_once()
    assert cog.bot is bot


def test_cog_unload_cancels_loop():
    cog = PizzaCog.__new__(PizzaCog)
    cog.price_check = MagicMock()
    PizzaCog.cog_unload(cog)
    cog.price_check.cancel.assert_called_once()
