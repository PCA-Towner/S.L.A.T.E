# test_slate_discord_bot.py

import pytest
from unittest.mock import patch, MagicMock
from slate.slate_discord_bot import DiscordBot
import unittest

@pytest.fixture
def bot():
    return DiscordBot()

def test_init(bot):
    assert bot.intents.integrations == True
    assert bot.intents.members == True
    assert bot.intents.message_content == True
    assert bot.tree is not None

@patch('discord.Bot.start')
async def test_start_with_token(mock_start, bot):
    token = "fake.token"
    await bot.start(token)
    mock_start.assert_called_once_with(token)

@patch('slate.slate_discord_bot.get_security_gate')
def test_on_ready(get_security_gate_mock, bot):
    bot._on_ready()
    get_security_gate_mock.assert_called_once()

@pytest.mark.asyncio
async def test_process_command(bot):
    mock_context = MagicMock()
    mock_context.command = MagicMock(name="ping")
    mock_context.author = MagicMock(id=123)
    mock_context.channel = MagicMock()

    await bot.process_command(mock_context)

    assert mock_context.respond.called

@pytest.mark.asyncio
async def test_process_command_not_available(bot):
    bot.DISCORD_AVAILABLE = False
    mock_context = MagicMock()
    mock_context.command = MagicMock(name="ping")
    mock_context.author = MagicMock(id=123)
    mock_context.channel = MagicMock()

    await bot.process_command(mock_context)

    assert not mock_context.respond.called