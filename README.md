<div align="center">

# Nivalis ❄️

**A festive Discord bot that brings a little joy to the holiday season — built for the [Black Python Devs](https://blackpythondevs.com) community.**

[![Python](https://img.shields.io/badge/Python-3.12%20recommended-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![discord.py](https://img.shields.io/badge/discord.py-2.7.1-5865F2?logo=discord&logoColor=white)](https://discordpy.readthedocs.io/)
[![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)](https://www.sqlite.org/)
[![Pillow](https://img.shields.io/badge/Pillow-image%20rendering-8A6D46)](https://pillow.readthedocs.io/)
[![Docker](https://img.shields.io/badge/Docker-ready-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](#contributing)
[![Black Python Devs](https://img.shields.io/badge/community-Black%20Python%20Devs-8A2BE2)](https://blackpythondevs.com)

*Warm wishes from us to you.*

</div>

---

## What is Nivalis?

Nivalis turns a Discord channel into a little holiday post office. Members can open a sealed envelope and discover a festive greeting, created just for them, on antique stationery.

Designed for the global Black Python Devs community, Nivalis celebrates the season without assuming that everyone observes the same holidays. Its messages are warm, inclusive and non-religious, written in the collective voice of the community.

Rather than sending direct messages or pinging an entire server, Nivalis can invite members to the shared mailbox in small, scheduled batches. Anyone with access to the mailbox can collect their letter at any time.

<div align="center">

<img src="assets/envelope.png" alt="An antique envelope with gold decorations and a red wax seal" width="360">

</div>

---

## Features

### The Holiday Post Office

- A permanent mailbox with an interactive **💌 Open your envelope** button.
- Each member receives their own distinct holiday letter, stored so that reopening the envelope returns the same message.
- Replies are ephemeral: only the member who opens their envelope sees the response in Discord.
- Letters are rendered into downloadable, 1024 × 1024 PNG images using Pillow.
- Antique parchment, gold ornamentation, wax seals and elegant calligraphy give every letter the same festive identity.
- No DMs, website, runtime AI API or external image-generation service required.

### Personalised, Inclusive Greetings

Nivalis combines curated openings, holiday wishes and closing sentiments to create a pool of **4,096 distinct letter combinations** (16 × 16 × 16). The messages do not reference members' names, activity statistics, achievements or assumptions about how they celebrate.

The stationery carries the fixed heading **“Warm wishes from us to you.”** and is signed **Black Python Devs**. Only the body changes for each recipient.

<div align="center">

<img src="assets/sample-letter.png" alt="Example of a finished Nivalis holiday letter on antique stationery" width="440">

</div>

### Scheduled Deliveries

| Feature | Behaviour |
|---|---|
| Small batches | Up to 50 individual mentions per notification |
| Configurable schedule | Multiple delivery windows at configured local times |
| Daily cap | Limits the total number of recipients reserved per day |
| Opt-out | Members can decline future notifications while keeping access to the mailbox |
| Duplicate prevention | SQLite tracks reserved recipients and delivery slots across restarts |
| Campaign end | Scheduling stops after the configured inclusive end date |

Scheduled delivery is **disabled by default in a fresh database**. It must be explicitly activated by an authorised operator. Bots, pending members, opted-out members, members who have already opened a letter and previously reserved recipients are excluded from scheduled invitations. Members must have access to the relevant channels.

A failed or ambiguous send is not automatically retried, prioritising avoidance of duplicate pings over guaranteed notifications. Members can still visit the mailbox themselves.

### How It Works

1. An administrator publishes the mailbox in `#holiday-mailbox`.
2. Nivalis optionally posts a small-group notification in `#holiday-deliveries`.
3. A member follows the link and clicks **Open your envelope**.
4. Nivalis retrieves or assigns their letter using SQLite.
5. Pillow renders the message on the stationery and Discord returns the finished image privately.

One member opening their letter does not invalidate the mailbox button for anybody else.

---

## Commands

### Community Commands

| Command / interaction | Description |
|---|---|
| 💌 Open your envelope | Open or revisit your individual holiday letter privately |
| `/holiday optout` | Opt out of future scheduled invitations; your letter remains available |

### Administration

| Command | Description |
|---|---|
| `/holiday setup mailbox: deliveries:` | Publish the permanent mailbox and select the delivery channel |
| `/holiday status` | Privately view campaign state, counts and schedule |
| `/holiday start` | Explicitly activate scheduled notifications |
| `/holiday pause` | Temporarily pause scheduled notifications |
| `/holiday resume` | Resume a paused campaign |
| `/holiday stop` | Permanently end scheduled delivery for the current campaign |

### Testing

| Command | Description |
|---|---|
| `/holiday preview` | Privately render a random sample without assigning a letter |
| `/holiday test` | Post a clearly labelled test notification mentioning only the invoking operator |
| `/holiday test-batch member1: [member2: ...]` | Send a test invitation to up to five selected non-bot members (batch-testing update) |

Test notifications do not consume scheduled delivery slots or add recipients to the delivery log. Opening the real mailbox, including during a test, does assign a letter for that server/database.

Management commands require server administrator permissions or an explicitly approved user ID when the delegated-operator update is installed. Commands are scoped to the configured Discord server.

---

## Getting Started

### Prerequisites

- [Python 3.12](https://www.python.org/downloads/) recommended (the Docker image uses Python 3.12)
- A Discord bot token from the [Discord Developer Portal](https://discord.com/developers/applications)
- Permission to install the bot and configure channels on a test server
- SQLite (included in Python; no separate database server needed)

### 1. Get the project

Clone the Nivalis repository from its Git hosting page, or download and extract the source. Open the project folder in VS Code.

From the project root (where the top-level `bot.py` lives):

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1` after creating the virtual environment.

### 2. Configure environment variables

Copy the example configuration:

```bash
cp .env.example .env
```

Set your token, server ID and campaign details in `.env`:

```dotenv
DISCORD_TOKEN=your_bot_token_here
DISCORD_GUILD_ID=your_server_id_here
DATABASE_PATH=data/holiday-test.db

CAMPAIGN_END_DATE=2026-12-30
DELIVERY_TIMEZONE=Europe/Berlin
DELIVERY_TIMES=12:00,18:00
DAILY_DELIVERY_LIMIT=50
DELIVERY_BATCH_SIZE=25
RENDER_CARDS=true
```

The example date is for the 2026 holiday campaign; change it for future events. All delivery times are in the configured time zone.

| Variable | Description |
|---|---|
| `DISCORD_TOKEN` | Secret Discord bot token (required) |
| `DISCORD_GUILD_ID` | Target server ID (required) |
| `DATABASE_PATH` | SQLite file; defaults to `data/holiday.db` |
| `CAMPAIGN_END_DATE` | Inclusive campaign end date (required) |
| `DELIVERY_TIMEZONE` | IANA time zone, e.g. `Europe/Berlin`; defaults to UTC |
| `DELIVERY_TIMES` | Comma-separated local 24-hour times, at least 15 minutes apart |
| `DAILY_DELIVERY_LIMIT` | Maximum reserved recipients per day (1–1,500; default 50) |
| `DELIVERY_BATCH_SIZE` | Maximum mentions per scheduled notification (1–50; default 25) |
| `RENDER_CARDS` | Original renderer toggle; keep `true` for the image-only release |

If the delegated-operator update is installed, an administrator may also approve specific account IDs through `HOLIDAY_ADMIN_IDS` (comma-separated numeric Discord user IDs). Do not use this to bypass server governance.

> Never commit `.env`, the bot token, or live SQLite databases to Git. Keep a separate database for each server and campaign, including testing.

### 3. Create and invite the Discord bot

1. Create a new application in the [Discord Developer Portal](https://discord.com/developers/applications).
2. On the Bot page, obtain the bot token and enable **Server Members Intent**. Message Content Intent and Presence Intent are not needed.
3. Configure Guild Install with the `bot` and `applications.commands` scopes.
4. Grant the bot View Channel, Read Message History, Send Messages, Embed Links and Attach Files.
5. Invite it to a private test server. Nivalis does not require Administrator or Mention Everyone permission.
6. In Discord, enable Developer Mode under Settings → Advanced. Right-click the server and copy its Server ID into `.env`.

### 4. Configure the holiday channels

| Channel | Purpose |
|---|---|
| `#holiday-mailbox` | Permanent envelope and private letter interactions |
| `#holiday-deliveries` | Small-group delivery notifications with mailbox links |

Members need View Channel and Read Message History to access the mailbox. Give eligible members access to the deliveries channel as well. Both channels can be read-only for ordinary members, provided the bot retains its posting permissions.

### 5. Run Nivalis

```bash
python bot.py
```

Run this from the project root, not from inside `holiday/`. Wait for the connection and command-sync confirmation.

In Discord, use:

```text
/holiday setup mailbox:#holiday-mailbox deliveries:#holiday-deliveries
/holiday preview
/holiday test
```

Check the image, the notification link and the behaviour for two different test accounts before starting any campaign.

### 6. Start a holiday campaign

Once the channels, opt-out process and delivery policy have been approved by moderators, use `/holiday start`.

For example, the following schedule permits up to 150 reservations per day, spread across six batches:

```dotenv
DELIVERY_TIMEZONE=Europe/Berlin
DELIVERY_TIMES=08:00,11:00,14:00,17:00,20:00,22:00
DAILY_DELIVERY_LIMIT=150
DELIVERY_BATCH_SIZE=25
```

For 1,273 eligible members, this would require a minimum of nine delivery days at full capacity. Members who open early, opt out or become ineligible reduce the queue; missed delivery windows or failed sends can reduce actual notifications. Notifications are not a guarantee of receipt.

The scheduler checks every 30 seconds, using a ten-minute window for each configured time. Missed windows are not replayed. A previously active campaign retains its state on restart; use `/holiday pause` or `/holiday stop` when you need scheduling disabled.

---

## Deploying on Fly.io

Nivalis is a Python background worker, not a web application. The repository includes a `Dockerfile` and `fly.toml` for optional deployment with one Fly Machine and a persistent SQLite volume.

**Before deploying the antique stationery update**, ensure that `assets/` is not excluded by `.dockerignore` and the Dockerfile copies it into the container:

```dockerfile
COPY assets ./assets
```

1. Install [flyctl](https://fly.io/docs/flyctl/install/) and authenticate.
2. Edit `fly.toml` to select your application name, region and campaign configuration.
3. Create an app and a persistent volume (use the region configured in `fly.toml`):

```bash
fly apps create YOUR_APP_NAME
fly volumes create holiday_data --region ams --size 1 --app YOUR_APP_NAME
```

4. Set `DISCORD_TOKEN` and `DISCORD_GUILD_ID` using Fly secrets, without exposing your token in shell history or the repository. Include approved operator IDs if using delegated access.
5. Stop the local bot before deploying a single production instance:

```bash
fly deploy --ha=false
fly status
fly machine list
fly logs
```

Confirm that only one Machine is running and that the persistent volume is mounted at `/data`. The database path in the Fly configuration should be `/data/holiday.db`.

If moving an existing campaign, preserve its database using a consistent SQLite backup with the bot stopped. Otherwise use a fresh database and publish a new mailbox. Never move a test database into production.

Fly.io hosting may incur charges. Deployment is optional; the bot can be run locally for development. Keep the bot online for as long as members should be able to open envelopes after scheduling ends.

See [Fly.io documentation](https://fly.io/docs/) for deployment and volume management.

---

## Project Structure

```text
Nivalis/
├── bot.py                       # Application entry point
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment variable template
├── .gitignore
├── .dockerignore
├── Dockerfile                   # Container definition
├── fly.toml                     # Optional Fly.io deployment
├── assets/
│   ├── envelope.png             # Shared sealed envelope
│   ├── sample-letter.png        # Finished example for reference
│   └── letter-template.png      # Stationery with blank body
├── holiday/
│   ├── bot.py                   # Discord commands, views and delivery logic
│   ├── config.py                # Environment configuration
│   ├── letters.py               # Curated letter combinations
│   ├── art.py                   # Dynamic Pillow rendering
│   ├── schedule.py              # Delivery-window calculation
│   ├── storage.py               # SQLite persistence and transactions
│   └── fonts/                   # Bundled DejaVu fonts and licence
├── data/                        # Local databases (created at runtime, ignored by Git)
├── tests/                       # Offline unit and mocked Discord tests
└── README.md
```

The blank template is used internally; members receive only the completed letter image in the image-only release. The sample image is not used to assign messages.

---

## Database Schema

| Table | Purpose |
|---|---|
| `settings` | Server ID, mailbox/channel IDs and campaign state |
| `letters` | Distinct letter bodies and their assigned member IDs |
| `optouts` | Members who decline scheduled notifications |
| `queue` | Persistent randomised delivery queue |
| `slots` | Claimed delivery windows, preventing repeated processing |
| `invites` | Recipient reservations and delivery outcomes |

SQLite transactions and unique constraints prevent assigning the same letter to different members and reserving the same scheduled recipient twice, while the letter pool has capacity. Delivery invitations are public to channel members; letter replies are private Discord interactions, not end-to-end encrypted.

Nivalis stores Discord IDs needed for assignment and delivery, not member activity histories or presence data. Restrict access to production databases and backups and agree on a retention period with community maintainers.

---

## Testing

From the project root, with the virtual environment active:

```bash
python -m unittest discover -s tests -v
```

The original repository includes offline tests for letter uniqueness, SQLite persistence, concurrency, permissions, scheduling and mocked Discord interactions. When changing the rendering or delegated permissions, update tests that assert the old image size, embed layout or administrator-only checks.

Before release, verify in a private Discord server:

- Two accounts receive different letters, and reopening returns the same assigned text.
- The letter image appears once and is visible only to the opening member.
- Notification links and persistent mailbox buttons survive a restart.
- Opt-outs and the delivery limit are respected.
- Pause, resume and stop work as intended.

---

## Troubleshooting

**Commands not showing in Discord**

- Check `DISCORD_GUILD_ID`, restart the bot and confirm the command-sync log.
- Ensure you invited the bot with the application commands scope.

**Database belongs to another Discord server**

- Check that the configured server ID and database file correspond.
- For testing, use a separate path such as `data/holiday-test.db`. Do not delete the production database.

**Card rendering failed / letter image missing**

- Verify that `holiday/art.py` defines both `envelope()` and `letter_card(body)`.
- Confirm `assets/letter-template.png`, `assets/envelope.png` and the bundled fonts are present.
- Check the Python traceback and use `/holiday preview` to test without assigning a letter.

**Repeated letter text above the image**

- Check that the image-only `send_letter()` implementation in `holiday/bot.py` is installed. Earlier versions also send a text embed.

**Unknown Message (404 / 10008)**

- The saved mailbox may have been deleted. In the intended server, use `/holiday setup` again to restore the mailbox and update the stored message reference.
- Avoid deleting a live mailbox while delivery links are in circulation.

**Unknown interaction or duplicate responses**

- Ensure only one instance of the bot is running with the same token.
- On macOS, stop the running process with Control + C and restart from the project root.

**Scheduled notifications not posting**

- Check `/holiday status`, channel access, Server Members Intent and the campaign dates.
- A fresh database remains idle until an operator explicitly starts the campaign.

---

## Contributing

Contributions and ideas are welcome! For new features or changes, open an issue or discuss them with the maintainers first.

- Keep messages warm, inclusive and free of assumptions about personal beliefs or holiday traditions.
- Respect member privacy and the opt-out process.
- Avoid mass mentions or unnecessary notification retries.
- Test changes in a private server and run the offline suite before opening a pull request.
- Never include real credentials, production databases or personal member data in contributions.

---

## Authors

| Name | Link |
|---|---|
| Sandra Ashipala | [LinkedIn](https://www.linkedin.com/in/sandraashipala/) |

## License

The repository licence should be confirmed by the project maintainers before publication. Bundled DejaVu fonts carry their own licence in `holiday/fonts/LICENSE.txt`.

---

<div align="center">

Built with care for the <a href="https://blackpythondevs.com">Black Python Devs</a> community 🐍✨

A little warmth, sent your way. 💌

</div>
