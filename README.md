# Eatzz

Food ordering for AI assistants: a commerce API, an authenticated MCP server, and **Genie**, a chat agent that
uses the same MCP tools.

- Architecture, data model and trade-offs: [ARCHITECTURE.md](ARCHITECTURE.md)
- Build plan: [PLAN.md](PLAN.md)

## Run with Docker

```bash
cp .env.example .env   # fill in your Azure OpenAI endpoint, key and deployment name
docker compose up --build
```

Open http://localhost:8000. Postgres data lives in the `eatzz_postgres_data` volume; the dataset seeds an empty
database on first start. `docker compose down -v` resets it.

## Run for development

```bash
cd backend && uv sync && uv run uvicorn app.main:app --reload
```
```bash
cd frontend && npm install && npm run dev
```

## Test logins

| Email | Password | Profile |
|---|---|---|
| demo.veg@eatzz.app | eatzz-demo-2026 | Bengaluru, vegetarian, peanut allergy |
| demo.nonveg@eatzz.app | eatzz-demo-2026 | Mumbai, non-vegetarian |

## MCP server

Endpoint: `/mcp` (Streamable HTTP, `Authorization: Bearer <token>`).

Get a test token:

```bash
curl -X POST http://localhost:8000/api/eval/token -H "Content-Type: application/json" \
  -d '{"diet":"veg","allergens":["peanut"],"city":"Bengaluru","budget":500}'
```

Try it in MCP Inspector (`npx @modelcontextprotocol/inspector`): choose Streamable HTTP, enter
`http://localhost:8000/mcp`, and add the header `Authorization: Bearer <token>`.

Tools: `search_restaurants`, `get_menu`, `add_to_cart`, `view_cart`, `preview_order`, `place_order`,
`track_order`, `cancel_order`. Parameters and shapes: [docs/CONTRACTS.md](docs/CONTRACTS.md).

`place_order` needs the `confirmation_id` from `preview_order`. Above ₹2,000 it also needs
`confirm_high_value: true`.

## Tests and evals

```bash
cd backend && uv run pytest
cd frontend && npm test && npm run e2e
cd backend && uv run python -m evals.run_evals --base-url http://127.0.0.1:8000
```

## Deploy

CI publishes `ghcr.io/umaarasi-k/eatzz:latest`. In [Azure Cloud Shell](https://shell.azure.com) run
[deploy/azure_deploy.sh](deploy/azure_deploy.sh). The package must be public for Azure to pull it.

## Feature status

_Filled in after verification._

## Eval results

_Filled in after the eval run._

## AI usage log

Built on 27 December 2026 with Claude Code (Claude Sonnet 5.6).

| Who | Did |
|---|---|
| Main session | Plan, contracts, stack research, Docker, CI, deploy script, docs, integration |
| `backend-builder` agent | Domain rules, persistence, auth, REST API, MCP server, tests |
| `ai-builder` agent | Genie agent, chat stream, guardrails, evals |
| `ui-builder` agent | React app and UI tests |
| Reviewer and verifier agents | Review and checks, definitions in `.claude/agents/` |

The human owner chose the deadline, the Azure OpenAI deployment and the hosting, and created the accounts and keys.
