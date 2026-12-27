# Eatzz architecture

## Diagram

```mermaid
flowchart LR
  browser[React web app] -->|REST| rest[REST API]
  browser -->|SSE chat| chat[Chat endpoint]
  chat --> genie[Genie LangGraph agent]
  genie -->|tool calls, user's bearer token| mcp[MCP server /mcp]
  assistant[Claude, Cursor, MCP Inspector] -->|Streamable HTTP| mcp
  genie --> llm[Azure OpenAI gpt-4.1-mini]
  rest --> usecases[Application use cases]
  mcp --> usecases
  usecases --> domain[Domain rules]
  usecases --> database[(Postgres or SQLite)]
  seeder[Dataset seeder] --> database
```

One FastAPI process serves the REST API, the MCP server, the chat stream and the built UI.

## Layers

| Layer | Folder | Depends on |
|---|---|---|
| Domain: diet, allergen, ETA, order status, confirmation rules | `backend/app/domain` | nothing |
| Application: one use case per action | `backend/app/application` | domain |
| Infrastructure: database, seeder, passwords, tokens | `backend/app/infrastructure` | application, domain |
| Interfaces: REST, MCP, chat | `backend/app/interfaces` | application |
| Agent: LangGraph graph and gates | `backend/app/agent` | MCP tools only for commerce actions |

## Data model

```mermaid
erDiagram
  USER ||--o| CART : has
  USER ||--o{ CONFIRMATION : requests
  USER ||--o{ ORDER : places
  RESTAURANT ||--o{ DISH : serves
  CART ||--o{ CART_ITEM : holds
  DISH ||--o{ CART_ITEM : referenced
  ORDER ||--o{ ORDER_LINE : contains
```

## Safety design

| Risk | Control |
|---|---|
| Allergen or diet violation | Domain policy on add, preview and place, for every client |
| Ordering without consent | `place_order` needs a single-use, expiring confirmation id bound to the cart contents |
| Model ordering on its own | Genie's model has no `place_order` tool; code calls it after the user says yes |
| Large accidental order | Above ₹2,000 a second confirmation is required |
| Prompt injection in restaurant data | Descriptions never leave the database through any API or tool |
| Invented facts | Cart and order text is built from tool output; a grounding check flags unsupported amounts |

## Trade-offs

- **One container, not services.** One live URL and no CORS; the parts cannot scale separately.
- **`mcp` pinned below 2.** `langchain-mcp-adapters` 0.3.2 requires it.
- **Order status computed from elapsed time.** No background worker, and it survives restarts; status is not pushed.
- **`is_open` decides whether a restaurant takes orders.** Opening hours are not enforced.
- **Free Render plan.** One instance that sleeps when idle, and its Postgres database expires after 30 days.
- **No database migrations yet.** Tables are created on startup.
