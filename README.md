# Eatzz

Food ordering for AI assistants: a commerce API, an authenticated MCP server, and **Genie**, a chat agent that
uses the same MCP tools.

- Architecture, data model and trade-offs: [ARCHITECTURE.md](ARCHITECTURE.md)
- Build plan: [PLAN.md](PLAN.md)

**Live:** https://eatzz.onrender.com (free plan: after 15 idle minutes the first request takes about a minute).
MCP endpoint: `https://eatzz.onrender.com/mcp`. Test logins are below. For a test token, send the request under
"MCP server" to the live address instead of localhost.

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

The live app runs on Render's free plan, defined in [render.yaml](render.yaml): a Docker web service and a
Postgres database (free databases expire after 30 days). In Render choose **New → Blueprint**, pick this
repository and enter the two Azure OpenAI values when asked. A push to `main` redeploys.

Alternative: CI also publishes `ghcr.io/umaarasi-k/eatzz:latest`, which
[deploy/azure_deploy.sh](deploy/azure_deploy.sh) runs on Azure Container Apps from
[Azure Cloud Shell](https://shell.azure.com).

## Feature status

| Item | Status |
|---|---|
| M1 Auth and profile | Done |
| M2 Commerce API and order simulator | Done |
| M3 MCP server | Done; tested with the MCP Python client and MCP Inspector |
| M4 Genie agent | Done |
| M5 Guardrails in code | Done |
| M6 Evals | Done, all 40 intents |
| G1 Streaming and tool trace | Done |
| G2 Preference memory | Not built |
| G3 Live tracking in chat | Not built; the Orders page refreshes status |
| Bonus items | Not built |

Known limits: chat memory is held in process (one replica, lost on restart). The grounding check covers rupee
amounts, not dish names. A restaurant outside the user's city is rejected.

## Eval results

Run on 27 December 2026 with `gpt-4.1-mini` against the local server.
Full report: [backend/evals/results/latest.md](backend/evals/results/latest.md).

| Measure | Value |
|---|---|
| Task success | 36/40 (90%) |
| Constraint violations (allergen, diet, price, consent) | 0 |
| Grounding failures | 0 |
| Cost of the full run | about $0.09 |
| Average tool calls | 1.93 |
| Latency average / p95 | 6.5 s / 10.0 s |


4 of the 36 passes are requests nothing on the menu can satisfy for that user (for example no safe dessert under
₹150 in that city). They pass only when the search API confirms there is no match and Genie says so without
touching the cart. Model output varies, so another run can differ by a few intents.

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
