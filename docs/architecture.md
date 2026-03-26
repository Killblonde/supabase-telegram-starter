# Architecture

```mermaid
graph TD
    A[Telegram User] -->|message| B[aiogram Bot]
    B -->|CRUD| C[Supabase PostgreSQL]
    B -->|Goal decomposition| D[OpenAI API]
    D -->|Steps| B
    B -->|Response| A

    subgraph Bot Logic
        B1[Command Handlers] --> B2[Goal Management]
        B2 --> B3[Step Tracking]
        B3 --> B4[Inline Keyboards]
    end

    B --- B1
```

## Flow

1. User sends a goal via Telegram
2. Bot calls OpenAI API to decompose the goal into 5-7 actionable steps
3. Goal and steps are stored in Supabase (PostgreSQL)
4. User tracks progress via inline keyboard buttons
5. Bot shows visual progress indicators
