"""Discord gateway adapter; no web service or privileged message-content intent."""
import asyncio
from datetime import datetime
import logging
import random

import discord
from discord import app_commands
from discord.ext import tasks

from . import art
from .config import Config
from .letters import SIGNATURE, generate_letters
from .schedule import due_slot
from .storage import Store

log = logging.getLogger(__name__)
GOLD = 0xC5A572
NO_MENTIONS = discord.AllowedMentions.none()
ANNOUNCEMENT = (
    "Somewhere between the conversations, the laughter, the quiet moments and "
    "the chaos, another year has almost passed.\n\n"
    "Before it does, we'd like to leave you with a little something.\n\n"
    "Whether you're here every day or quietly watching from the sidelines, "
    "there's an envelope waiting for you.\n\n"
    "A little warmth from our corner of the world to yours.\n\n"
    "**With love, Black Python Devs 🤍**"
)
DELIVERIES = (
    ("📮 You've got holiday mail!", "A little envelope has found its way to you. Whenever you have a quiet moment, stop by the Holiday Post Office. There's something lovely waiting for you."),
    ("💌 A little joy has arrived", "The postmaster has been busy, and a little kindness is waiting for you in the mailbox. Come by whenever you like."),
    ("✨ From our little corner of the world to yours", "An envelope, a little warmth, and a wish for beautiful things to come. Your holiday mail is waiting."),
    ("📮 A knock from the postmaster", "Just stopping by to let you know a little holiday kindness has been left for you. Collect your envelope whenever you have a moment."),
)


class MailboxLink(discord.ui.View):
    def __init__(self, url):
        super().__init__(timeout=None)
        self.add_item(discord.ui.Button(label="Collect your holiday mail", emoji="💌",
                                        style=discord.ButtonStyle.link, url=url))


def delivery_payload(ids, url, *, test=False):
    title, body = random.choice(DELIVERIES)
    embed = discord.Embed(title=("TEST · " if test else "")+title,
                         description=body+"\n\n*With love, Black Python Devs 🤍*",
                         color=GOLD)
    content = " ".join(f"<@{i}>" for i in ids)
    assert len(content) <= 2000 and 1 <= len(ids) <= 50
    return dict(content=content, embed=embed, view=MailboxLink(url),
                allowed_mentions=discord.AllowedMentions(
                    users=[discord.Object(id=i) for i in ids], roles=False,
                    everyone=False, replied_user=False))


class HolidayEnvelope(discord.ui.View):
    def __init__(self, client):
        super().__init__(timeout=None)
        self.client = client

    @discord.ui.button(label="Open your envelope", emoji="💌",
                       style=discord.ButtonStyle.secondary, custom_id="bpd:holiday:open:v1")
    async def open_envelope(self, interaction: discord.Interaction, button: discord.ui.Button):
        if interaction.guild_id != self.client.config.guild_id:
            await interaction.response.send_message("This mailbox belongs to another community.", ephemeral=True)
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        async with self.client.delivery_lock:
            body = await asyncio.to_thread(self.client.store.letter, interaction.user.id)
        if body is None:
            await interaction.followup.send("We're preparing more holiday mail. Please check back soon. 🤍",
                                            ephemeral=True, allowed_mentions=NO_MENTIONS)
            return
        await self.client.send_letter(interaction, body)

    async def on_error(self, interaction, error, item):
        log.error("Envelope interaction failed: %s", type(error).__name__)
        await private_error(interaction)


async def private_error(i):
    try:
        if i.response.is_done():
            await i.followup.send("Something went wrong. Please try again or contact a moderator.",
                                  ephemeral=True, allowed_mentions=NO_MENTIONS)
        else:
            await i.response.send_message("Something went wrong. Please try again or contact a moderator.",
                                          ephemeral=True, allowed_mentions=NO_MENTIONS)
    except discord.HTTPException:
        log.warning("Could not send private error response.")


class HolidayBot(discord.Client):
    def __init__(self, config: Config):
        intents = discord.Intents.none()
        intents.guilds = True
        intents.members = True
        super().__init__(intents=intents, allowed_mentions=NO_MENTIONS,
                         member_cache_flags=discord.MemberCacheFlags.none(),
                         chunk_guilds_at_startup=False)
        self.config = config
        self.store = Store(config.database, config.guild_id)
        self.delivery_lock = asyncio.Lock()
        self.tree = app_commands.CommandTree(self)
        self.group = app_commands.Group(name="holiday", description="The Holiday Post Office")
        self.add_commands()
        self.tree.add_command(self.group, guild=discord.Object(id=config.guild_id))
        self.tree.error(self.command_error)

    async def setup_hook(self):
        await asyncio.to_thread(self.store.initialize)
        self.add_view(HolidayEnvelope(self))
        synced = await self.tree.sync(
            guild=discord.Object(id=self.config.guild_id)
        )

        log.info(
            "Synced %s commands to server %s: %s",
            len(synced),
            self.config.guild_id,
            [command.name for command in synced]
        )
        self.scheduler.start()

    async def on_ready(self):
        log.info("Holiday Post Office connected.")

    async def close(self):
        self.scheduler.cancel()
        await super().close()

    async def command_error(self, interaction, error):
        if isinstance(error, app_commands.CheckFailure):
            message = "Only authorized holiday campaign operators may use this command."
            if not interaction.response.is_done():
                await interaction.response.send_message(message, ephemeral=True)
                return
        log.error(
            "Command failed: %s",
            error,
            exc_info=(
                type(error),
                error,
                error.__traceback__
            )
        )
        await private_error(interaction)

    async def send_letter(self, i, body):
        try:
            image = await asyncio.to_thread(
                art.letter_card, body
            )

            await i.followup.send(
                file=discord.File(
                    image,
                    filename="holiday-letter.png",
                    description=body,
                ),
                ephemeral=True,
                allowed_mentions=NO_MENTIONS,
            )

        except Exception:
            log.exception("Card rendering failed.")

            await i.followup.send(
                "Please try opening your envelope again.",
                ephemeral=True,
            )

    async def channels(self, settings):
        guild = self.get_guild(self.config.guild_id)
        if not guild:
            raise RuntimeError("Configured server unavailable.")
        mailbox = guild.get_channel(int(settings["mailbox_channel"]))
        deliveries = guild.get_channel(int(settings["delivery_channel"]))
        if not isinstance(mailbox, discord.TextChannel) or not isinstance(deliveries, discord.TextChannel):
            raise RuntimeError("Configured channels not found.")
        msg = await mailbox.fetch_message(int(settings["mailbox_message"]))
        if msg.author.id != self.user.id:
            raise RuntimeError("Mailbox message was not posted by this bot.")
        return guild, mailbox, deliveries, msg

    @tasks.loop(seconds=30)
    async def scheduler(self):
        try:
            await self.tick()
        except Exception as exc:
            log.error("Scheduled delivery skipped: %s", type(exc).__name__)

    @scheduler.before_loop
    async def before_scheduler(self):
        await self.wait_until_ready()

    async def tick(self):
        if not self.is_ready():
            return
        now = datetime.now(self.config.timezone)
        settings = await asyncio.to_thread(self.store.settings)
        if settings["state"] != "running":
            return
        if now.date() > self.config.end_date:
            async with self.delivery_lock:
                if (await asyncio.to_thread(self.store.settings))["state"] == "running":
                    await asyncio.to_thread(self.store.set_settings,state="expired")
            return
        slot = due_slot(now,self.config.slots,self.config.end_date)
        if not slot or await asyncio.to_thread(self.store.slot_used,slot):
            return
        guild, mailbox, channel, msg = await self.channels(settings)
        # Fetch complete membership only at delivery time; don't log or store profiles.
        eligible = []
        async for member in guild.fetch_members(limit=None):
            if (not member.bot and not member.pending
                and mailbox.permissions_for(member).view_channel
                and mailbox.permissions_for(member).read_message_history
                and channel.permissions_for(member).view_channel):
                eligible.append(member.id)
        async with self.delivery_lock:
            # Settings might have changed while fetching members.
            if await asyncio.to_thread(self.store.settings) != settings:
                return
            current = datetime.now(self.config.timezone)
            if due_slot(current,self.config.slots,self.config.end_date) != slot:
                return
            ids, complete = await asyncio.to_thread(
                self.store.claim,eligible,slot,now.date().isoformat(),
                self.config.daily_limit,self.config.batch_size)
            if complete:
                log.info("Delivery campaign complete.")
            if not ids:
                return
            try:
                await channel.send(**delivery_payload(ids,msg.jump_url))
            except Exception:
                await asyncio.to_thread(self.store.finish,slot,False)
                log.warning("Delivery outcome uncertain; batch will not be retried.")
                return
            await asyncio.to_thread(self.store.finish,slot,True)
            log.info("Scheduled batch delivered (%d invitations).",len(ids))

    def add_commands(self):
        import os

        async def is_holiday_admin(interaction):
            allowed_ids = {
                value.strip()
                for value in os.getenv(
                    "HOLIDAY_ADMIN_IDS", ""
                ).split(",")
                if value.strip().isdigit()
            }

            return (
                interaction.guild_id == self.config.guild_id
                and (
                    interaction.permissions.administrator
                    or str(interaction.user.id) in allowed_ids
                )
            )

        group = self.group

        @group.command(name="setup",description="Publish the permanent mailbox and choose delivery channel")
        @app_commands.check(is_holiday_admin)
        async def setup(i: discord.Interaction, mailbox: discord.TextChannel, deliveries: discord.TextChannel):
            await i.response.defer(ephemeral=True,thinking=True)
            if mailbox.id == deliveries.id:
                await i.followup.send("Choose separate mailbox and delivery channels.",ephemeral=True)
                return
            async with self.delivery_lock:
                s = await asyncio.to_thread(self.store.settings)
                if s["state"] == "running":
                    await i.followup.send("Pause deliveries before changing channels.",ephemeral=True)
                    return
                me = i.guild.me
                for ch in (mailbox, deliveries):
                    p = ch.permissions_for(me)
                    if not (p.view_channel and p.send_messages and p.embed_links and
                            p.read_message_history and p.attach_files):
                        await i.followup.send("The bot needs View Channel, Read Message History, Send Messages, Embed Links and Attach Files in both channels.",ephemeral=True)
                        return
                if s.get("mailbox_channel") == str(mailbox.id):
                    try:
                        existing = await mailbox.fetch_message(int(s["mailbox_message"]))
                    except discord.NotFound:
                        existing = None
                    if existing and existing.author.id == self.user.id:
                        await asyncio.to_thread(self.store.set_settings,delivery_channel=deliveries.id)
                        await i.followup.send(f"Mailbox already exists: {existing.jump_url}",ephemeral=True)
                        return
                embed = discord.Embed(title="💌 You've got holiday mail.",description=ANNOUNCEMENT,color=GOLD)
                embed.set_image(url="attachment://envelope.png")
                embed.set_footer(text="The Holiday Post Office")
                image = await asyncio.to_thread(art.envelope)
                msg = await mailbox.send(embed=embed,view=HolidayEnvelope(self),
                                         file=discord.File(image,filename="envelope.png",
                                                           description="A sealed cream envelope with a gold wax seal."),
                                         allowed_mentions=NO_MENTIONS)
                await asyncio.to_thread(self.store.set_settings,mailbox_channel=mailbox.id,
                                        mailbox_message=msg.id, delivery_channel=deliveries.id)
            await i.followup.send(f"Mailbox ready: {msg.jump_url}. Pin it if you like. Scheduling has not been started.",ephemeral=True)

        @group.command(name="preview",description="Preview a private sample letter without assigning one")
        @app_commands.check(is_holiday_admin)
        async def preview(i: discord.Interaction):
            await i.response.defer(ephemeral=True,thinking=True)
            await self.send_letter(i,random.choice(generate_letters()))

        @group.command(name="test",description="Send one clearly labelled test delivery mentioning only you")
        @app_commands.check(is_holiday_admin)
        async def test(i: discord.Interaction):
            await i.response.defer(ephemeral=True,thinking=True)
            _,_,channel,msg = await self.channels(await asyncio.to_thread(self.store.settings))
            await channel.send(**delivery_payload([i.user.id],msg.jump_url,test=True))
            await i.followup.send("Test invitation posted. No campaign queue entries changed.",ephemeral=True)

        @group.command(
            name="test-batch",
            description="Send a test delivery to selected members"
        )
        @app_commands.check(is_holiday_admin)
        async def test_batch(
            i: discord.Interaction,
            member1: discord.Member,
            member2: discord.Member = None,
            member3: discord.Member = None,
        ):
            await i.response.defer(
                ephemeral=True,
                thinking=True,
            )

            members = (
                member1,
                member2,
                member3
            )

            ids = list(
                dict.fromkeys(
                    m.id
                    for m in members
                    if m is not None and not m.bot
                )
            )

            if not ids:
                await i.followup.send(
                    "Please select at least one valid member.",
                    ephemeral=True,
                )
                return

            settings = await asyncio.to_thread(
                self.store.settings
            )

            _, _, channel, msg = await self.channels(settings)

            await channel.send(
                **delivery_payload(
                    ids,
                    msg.jump_url,
                    test=True,
                )
            )

            await i.followup.send(
                f"Test delivery sent to {len(ids)} members. "
                "The production delivery queue is unchanged.",
                ephemeral=True,
            )

        async def transition(i, action):
            await i.response.defer(ephemeral=True,thinking=True)
            async with self.delivery_lock:
                s = await asyncio.to_thread(self.store.settings)
                state = s["state"]
                if action in ("start","resume"):
                    if datetime.now(self.config.timezone).date() > self.config.end_date:
                        await i.followup.send("Campaign end date has passed.",ephemeral=True)
                        return
                    if state not in (("idle",) if action=="start" else ("paused",)):
                        await i.followup.send(f"Cannot {action} from state {state}.",ephemeral=True)
                        return
                    await self.channels(s)
                    target = "running"
                elif action=="pause" and state=="running":
                    target = "paused"
                elif action=="stop" and state in ("idle","paused","running"):
                    target = "stopped"
                else:
                    await i.followup.send(f"Cannot {action} from state {state}.",ephemeral=True)
                    return
                await asyncio.to_thread(self.store.set_settings,state=target)
            await i.followup.send(f"Campaign is now {target}.",ephemeral=True)

        @group.command(name="start",description="Explicitly activate scheduled notifications")
        @app_commands.check(is_holiday_admin)
        async def start(i: discord.Interaction):
            await transition(i,"start")

        @group.command(name="pause",description="Pause scheduled notifications")
        @app_commands.check(is_holiday_admin)
        async def pause(i: discord.Interaction):
            await transition(i,"pause")

        @group.command(name="resume",description="Resume a paused campaign")
        @app_commands.check(is_holiday_admin)
        async def resume(i: discord.Interaction):
            await transition(i,"resume")

        @group.command(name="stop",description="End scheduled notifications permanently")
        @app_commands.check(is_holiday_admin)
        async def stop(i: discord.Interaction):
            await transition(i,"stop")

        @group.command(name="status",description="View private campaign status")
        @app_commands.check(is_holiday_admin)
        async def status(i: discord.Interaction):
            await i.response.defer(ephemeral=True,thinking=True)
            settings = await asyncio.to_thread(self.store.settings)
            counts = await asyncio.to_thread(self.store.status)
            text = "\n".join(f"{k.title()}: {v}" for k,v in counts.items())
            await i.followup.send(f"State: **{settings['state']}**\n{text}\nDaily limit: {self.config.daily_limit}\nBatch size: {self.config.batch_size}\nEnds: {self.config.end_date} ({self.config.timezone})\nQueue counts reflect the last delivery scan.",ephemeral=True)

        @group.command(name="optout",description="Do not ping me for holiday deliveries")
        async def optout(i: discord.Interaction):
            await i.response.defer(ephemeral=True,thinking=True)
            async with self.delivery_lock:
                await asyncio.to_thread(self.store.optout,i.user.id)
            await i.followup.send("You're opted out of future holiday invitations. Your envelope is still waiting if you'd like to open it. 🤍",ephemeral=True)
