# Supabase Telegram Starter

A starter kit for building AI-powered Telegram bots with Supabase backend. Based on a goal-tracking bot that uses AI to decompose goals into actionable steps.

## Architecture

```mermaid
graph TD
    A[Telegram User] -->|message| B[aiogram Bot]
    B -->|CRUD| C[Supabase PostgreSQL]
    B -->|Goal decomposition| D[OpenAI API]
    D -->|Steps| B
    B -->|Response| A
```

## Tech Stack
- Python 3.11+
- aiogram 3.x (Telegram Bot Framework)
- Supabase (PostgreSQL + Auth + API)
- OpenAI API (Goal decomposition with AI)
- Docker

## Quick Start

1. Clone the repository:
```bash
git clone https://github.com/Killblonde/supabase-telegram-starter.git
cd supabase-telegram-starter
```

2. Set up Supabase:
   - Create a project at [supabase.com](https://supabase.com)
   - Run the SQL from `docs/supabase-schema.sql`

3. Configure environment:
```bash
cp .env.example .env
# Fill in your API keys
```

4. Run with Docker:
```bash
docker-compose up -d
```

Or run directly:
```bash
pip install -r requirements.txt
python bot.py
```

## Features
- AI-powered goal decomposition into actionable steps
- Full CRUD operations via Supabase
- Interactive inline keyboards for step tracking
- Progress tracking with visual indicators
- Clean bot architecture with aiogram 3.x

## Bot Commands
- `/start` — Register and get started
- `/goal` — Set a new goal (AI breaks it into steps)
- `/status` — View all goals and progress
- `/done` — Mark a step as completed
- `/help` — Show available commands

## Project Structure
```
├── bot.py              # Main bot logic
├── requirements.txt    # Python dependencies
├── .env.example        # Environment variables template
├── Dockerfile          # Container setup
├── docker-compose.yml  # Docker Compose config
└── docs/
    ├── architecture.md # Architecture diagram
    └── supabase-schema.sql # Database schema
```

## Author
**Roman Sukhov** — AI Engineer & Automation Specialist
- Telegram: [@sukhov_live](https://t.me/sukhov_live)
- YouTube: [@Sukhov_live](https://youtube.com/@Sukhov_live)
- Web: [24-ai.ru](https://24-ai.ru)
