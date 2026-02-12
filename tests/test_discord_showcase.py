# test_discord_showcase.py

import os
import asyncio
from unittest.mock import MagicMock, patch
import pytest
from discord.ext import commands
from discord import Guild, Channel
from slate.discord_showcase import SHOWCASE_ENABLED, SHOWCASE_CHANNEL, ShowcaseScheduler

@pytest.fixture
def bot():
    return commands.Bot(command_prefix='!')

@pytest.fixture
def security_gate():
    return MagicMock()

def test_init(bot, security_gate):
    scheduler = ShowcaseScheduler(bot, security_gate)
    assert scheduler.bot == bot
    assert scheduler.security == security_gate
    assert scheduler._last_run == {}
    assert scheduler._tip_index == 0
    assert not scheduler._running

def test_get_showcase_channel(bot):
    guild1 = Guild(name="Guild1")
    guild2 = Guild(name="Guild2")
    bot.guilds = [guild1, guild2]
    channel1 = Channel(name=SHOWCASE_CHANNEL)
    channel2 = Channel(name="general")
    guild1.text_channels = [channel1]
    guild2.text_channels = [channel2]

    scheduler = ShowcaseScheduler(bot, MagicMock())
    assert scheduler._get_showcase_channel() == channel1

def test_run_loop(bot, security_gate):
    with patch('asyncio.sleep') as mock_sleep:
        scheduler = ShowcaseScheduler(bot, security_gate)
        scheduler.run_loop()
        mock_sleep.assert_called_once_with(0)  # Wait for bot to be fully ready