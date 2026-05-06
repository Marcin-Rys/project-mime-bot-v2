# Project MIME v2 — Discord Bot with Microservices

A modular Discord bot built with **discord.py**, **PostgreSQL**, and **Docker**, designed to be extensible, scalable, and easy to deploy.
It is prepared to be deployed on VPS in Docker container, both main M.I.M.E bot program and database, but feel free to change DB to outside one.
This is version v2 with complete different attempt as I'm constantly growing my knowledge, so v1 github will stay as is, per archive, and I'll make attempts to migrate and add more things to it.


**I was using AI Copilot to write it down, as this project is meant to be an DIY attempt to make functional bot and learn how actually programming works. See AI disclaimer at the end of this readme**

## Features 

### User Commands (Fun Modules)
- 💬 **auto_responder** — Trigger responses on keywords


### Admin Features


### Microservices


## Tech Stack

- **Discord.py** 2.7.1 — Discord API wrapper
- **PostgreSQL** — Primary database
- **Docker & Docker Compose** — Development & production
- **asyncpg** — Async PostgreSQL client

## Quick Start

### Prerequisites
- Docker & Docker Compose
- PostgreSQL 14+ (or use Docker image)
- Discord bot token from [Developer Portal](https://discord.com/developers)

### Local Development

1. **Clone & setup:**
   ```bash
   cd project-mime-bot-v2
   cp .env.example .env
   # Edit .env with your Discord token and DB data
   ```

2. **Start PostgreSQL + Bot:**
   ```bash
   docker-compose up --build
   ```

4. **Bot should be online**


## Configuration

Bot configuration is **per-guild** and stored in PostgreSQL:

- Module enable/disable
- Language preference
- Module own settings/variables(like auto-responder one.)


## AI Disclaimer

This is a **learning project**. The agent acted as a code reviewer and learning companion:

1. **I tell agent what i need to be done** — The agent(or I) then writes down a code, and both of us suggests improvements. My decision is last one.
2. **The agent explains "why"** — Learn design patterns, not just copy-paste
3. **No auto test by agent** — The agent validates your approach
4. **No auto-execution of code by agent**

See [AGENTS.md](AGENTS.md) for how the agent operates.

## License

GNU Affero General Public License v3.0 (AGPL-3.0) — See [LICENSE](LICENSE) for details.

## Author

Marcin Ryś

---

**Status**: MIME_v2_0_0
**Last Updated**: 2026-05-06
