"""Offline Discord adapter tests; no tokens or network calls."""

from datetime import date, time
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, MagicMock

from zoneinfo import ZoneInfo
from holiday.bot import HolidayBot, HolidayEnvelope, delivery_payload
from holiday.config import Config


class DiscordAdapter(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.bot = HolidayBot(
            Config(
                123,
                Path(self.temp.name) / "db",
                date(2027, 1, 17),
                ZoneInfo("UTC"),
                (time(12),),
                50,
                25,
                True,
            )
        )
        self.bot.store.initialize()

    async def asyncTearDown(self):
        await self.bot.close()

    async def test_persistent_button_and_ephemeral_letter(self):
        view = HolidayEnvelope(self.bot)
        self.assertTrue(view.is_persistent())
        i = MagicMock()
        i.guild_id = 123
        i.user.id = 42
        i.response.defer = AsyncMock()
        i.followup.send = AsyncMock()
        await view.children[0].callback(i)
        i.response.defer.assert_awaited_once_with(ephemeral=True, thinking=True)
        args = i.followup.send.await_args.kwargs
        self.assertTrue(args["ephemeral"])
        self.assertIn(self.bot.store.letter(42), args["embed"].description)
        self.assertIn("file", args)

    async def test_wrong_guild(self):
        view = HolidayEnvelope(self.bot)
        i = MagicMock()
        i.guild_id = 999
        i.response.send_message = AsyncMock()
        await view.children[0].callback(i)
        self.assertTrue(i.response.send_message.await_args.kwargs["ephemeral"])
        self.assertEqual(self.bot.store.status()["letters"], 0)

    async def test_link_and_mention_allowlist(self):
        url = "https://discord.com/channels/123/456/789"
        kwargs = delivery_payload([10, 20], url)
        self.assertEqual(kwargs["content"], "<@10> <@20>")
        self.assertEqual(kwargs["view"].children[0].url, url)
        mentions = kwargs["allowed_mentions"].to_dict()
        self.assertEqual(set(mentions["users"]), {10, 20})
        self.assertNotIn("everyone", mentions["parse"])
        self.assertNotIn("roles", mentions["parse"])

    async def test_commands_permissions(self):
        admin = {
            "setup",
            "preview",
            "test",
            "start",
            "pause",
            "resume",
            "stop",
            "status",
        }
        commands = {c.name: c for c in self.bot.group.commands}
        self.assertEqual(set(commands), admin | {"optout"})
        for name in admin:
            self.assertTrue(commands[name].checks)
        self.assertFalse(commands["optout"].checks)

    async def test_scheduler_end_to_end_mocked(self):
        from datetime import datetime
        from unittest.mock import patch

        self.bot.store.set_settings(state="running")
        self.bot.store.optout(2)
        self.bot.store.letter(3)
        members = []
        for n in range(1, 8):
            m = MagicMock(id=n, bot=n == 7, pending=False)
            members.append(m)

        async def fetch_members(**kwargs):
            for m in members:
                yield m

        guild = MagicMock()
        guild.fetch_members = fetch_members
        mailbox = MagicMock()
        mailbox.permissions_for.return_value.view_channel = True
        mailbox.permissions_for.return_value.read_message_history = True
        delivery = MagicMock()
        delivery.permissions_for.return_value.view_channel = True
        delivery.send = AsyncMock()
        message = MagicMock(jump_url="https://discord.com/channels/123/456/789")
        with patch.object(self.bot, "is_ready", return_value=True), patch.object(
            self.bot,
            "channels",
            new=AsyncMock(return_value=(guild, mailbox, delivery, message)),
        ), patch("holiday.bot.datetime") as dt:
            dt.now.return_value = datetime(2027, 1, 1, 12, tzinfo=ZoneInfo("UTC"))
            await self.bot.tick()
            await self.bot.tick()
        delivery.send.assert_awaited_once()
        mentions = delivery.send.await_args.kwargs["allowed_mentions"].to_dict()[
            "users"
        ]
        self.assertEqual(set(mentions), {1, 4, 5, 6})
        self.assertEqual(self.bot.store.status()["sent"], 4)

    async def test_scheduler_send_failure_not_retried(self):
        from datetime import datetime
        from unittest.mock import patch

        self.bot.store.set_settings(state="running")

        async def fetch_members(**kwargs):
            yield MagicMock(id=42, bot=False, pending=False)

        guild = MagicMock()
        guild.fetch_members = fetch_members
        mailbox = MagicMock()
        channel = MagicMock()
        channel.send = AsyncMock(side_effect=TimeoutError)
        msg = MagicMock(jump_url="https://discord.com/channels/123/456/789")
        with patch.object(self.bot, "is_ready", return_value=True), patch.object(
            self.bot,
            "channels",
            new=AsyncMock(return_value=(guild, mailbox, channel, msg)),
        ), patch("holiday.bot.datetime") as dt:
            dt.now.return_value = datetime(2027, 1, 1, 12, tzinfo=ZoneInfo("UTC"))
            await self.bot.tick()
            await self.bot.tick()
        channel.send.assert_awaited_once()
        self.assertEqual(self.bot.store.status()["uncertain"], 1)
