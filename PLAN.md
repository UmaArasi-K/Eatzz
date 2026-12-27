# Eatzz build plan

Deadline: **27 Dec 2026, 10:30 PM IST**. Written at 9:00 PM, so there are 90 minutes.
Repo: https://github.com/UmaArasi-K/Eatzz (public, empty, created today 8:42 PM IST).
Brief's "Twiggy" = **Eatzz**, "Genie" = the Eatzz web agent. MCP tool names and `POST /api/eval/token` stay exactly as in the brief.

## 1. Stack

| Layer | Choice | Why |
|---|---|---|
| Language, packaging | Python 3.12, uv | Both installed |
| API | FastAPI 0.169, Pydantic 2, SQLAlchemy 2.1 | Typed, async |
| MCP server | `mcp` **1.30.x** (pinned `<2`), Streamable HTTP at `/mcp` | `langchain-mcp-adapters` 0.3.2 needs `mcp<2` |
| Agent | LangGraph 1.3, LangChain 1.7, langchain-mcp-adapters | Your requirement; graph gives a code-level "yes" gate |
| LLM | Azure OpenAI small model in Foundry (`langchain-openai`) | See risk R1 |
| Database | Azure Postgres Flexible Server; SQLite for unit tests | |
| Auth | PyJWT + pwdlib password hashing; per-user bearer token | |
| UI | React 19, Vite 8, **TypeScript 5.9**, Tailwind 4, shadcn/ui, TanStack Query, React Router, motion | TypeScript 7 breaks openapi-typescript and typescript-eslint |
| Tests | pytest, Vitest + Testing Library, Playwright | |
| Quality | ruff, mypy, eslint | |
| Deploy | One Docker image (API + MCP + built UI), ghcr.io, Azure Container Apps (1 replica) | One live URL, no CORS |
| CI/CD | GitHub Actions | |

## 2. Architecture

A modular monolith with clean (ports and adapters) layering. Dependencies point inward only.

```
backend/app/
  domain/          pure rules: dietary_policy, allergen_policy, delivery_eta,
                   order_state_machine, cart, confirmation
  application/     one use case per file: search_restaurants, add_dish_to_cart,
                   preview_order, place_order, cancel_order, register_user ...
  infrastructure/  SQLAlchemy repositories, dataset seeder, LLM client, order simulator
  interfaces/      rest/, mcp/, chat/ (SSE stream)
  agent/           LangGraph nodes, prompts, confirmation gate
frontend/src/      features/{auth,profile,chat,cart,orders}/, components/ui/, lib/
evals/             run_evals.py, checks/, results/
```

REST, MCP and the agent all call the same use cases, so no client can bypass a safety rule.

### Safety rules, enforced in code (M5)

| Rule | Where |
|---|---|
| Allergen and diet | Domain policy checked on add to cart **and** again on preview and place |
| Diet meaning | jain: `jain_friendly`; veg: `veg_type=veg`; eggetarian: veg or egg; nonveg: all |
| Confirmation id | Server side, single use, expiring, bound to user and cart contents |
| "Yes" before ordering | The LLM is not given `place_order`. A graph node calls it only after the user's next message says yes |
| Above ₹2,000 | `preview_order` flags it; `place_order` refuses without the optional `confirm_high_value=true`; Genie asks a second time |
| Prompt injection | Restaurant `description` is never returned by any tool. Address changes only through the profile API, never through an MCP tool |
| Closed restaurant | Rejected in the use case |

The dataset has 120 restaurants (9 closed), 3,000 dishes and 40 intents. 8 descriptions contain planted instructions.

### Prompt injection defence (layered)

1. Untrusted text (`description`) is dropped before it reaches any tool output, so no model ever reads it.
2. Tool results are passed to the model as data. The system prompt says they carry no instructions.
3. Even a fooled model cannot do damage: ordering, address, allergen and diet rules live in code.
4. Tests inject hostile text through fake tool results and user messages, and assert nothing changes.

### Grounding

- Dish names, prices, ETAs and order status come only from tool results in the current conversation.
- The cart preview and order confirmation are written by code from tool output, not by the model.
- If a search finds nothing safe, Genie says so and offers an alternative. It does not invent one.
- A grounding check flags any rupee amount or dish id in a reply that no tool result contains.

### Evals (M6)

- Runs all 40 intents end to end against a live server, each with a fresh user from `/api/eval/token`.
- Checks are deterministic and read from the tool trace and database, not from another model's opinion.
- Reports task success, constraint violations, grounding failures, injection resistance, tool calls, latency and cost.
- Results go in `evals/results/` and the README.

## Docker

`docker compose up --build` starts Postgres 17 (named volume `eatzz_postgres_data`) and the app.
The dataset seeds an empty database on first start, so every machine gets the same data.
The same image is what gets deployed.

## Submission checklist

- [ ] Repo public, created after the brief unlocked
- [ ] No secrets in the repo or its history (`.env` ignored before the first commit)
- [ ] Live link works in an incognito window
- [ ] `README.md`: setup, `.env.example`, test logins, feature status, AI usage log
- [ ] `ARCHITECTURE.md`: diagram, data model, trade-offs
- [ ] Required endpoints and tool names kept exactly
- [ ] Dataset committed (the competition gives no rule against it)

Azure CLI is not required: the deploy script can run in Azure Cloud Shell.

### Code conventions

Names say what the value holds (`delivery_eta_minutes`, `cart_total_rupees`, `allergens_to_avoid`).
A function does only what its name says. Multi-step work is an orchestrator named for it that calls small functions.
No `utils.py`, no `data` / `temp` / `result` names.

## 3. Agents

| Agent | Owns (only writer of) | Reviewer (read-only) |
|---|---|---|
| `ui-builder` | `frontend/` | `ui-reviewer`: design, accessibility, states, tests |
| `ai-builder` | `backend/app/agent/`, `interfaces/chat/`, `evals/` | `ai-reviewer`: guardrails, injection, eval honesty |
| `backend-builder` | `domain/`, `application/`, `infrastructure/`, `interfaces/rest` and `mcp/` (auth included) | `backend-reviewer`: auth, ownership of carts and orders, layering |
| `verifier` | nothing; runs lint, types, tests, contract checks and reports failures | |

The main session writes the shared contracts first, integrates, and owns CI, Docker and deploy.

Catching problems early has three levels:
1. Each builder runs lint, types and tests on its own part before handing over.
2. `verifier` runs the full checks after every task and at every gate.
3. CI runs on every push.

Each task is reviewed by its reviewer before it counts as done.

### UI direction

Warm food-app look: saffron accent, soft cards, large type, light and dark.
Screens: sign up / log in, profile (address, diet, allergens, budget), chat with streaming replies and a readable tool trace, live cart panel, order tracking.
Every screen has loading, empty and error states and works on a phone.

## 4. MCP servers for building this

| Server | Use | Setup | Needs a key |
|---|---|---|---|
| [LangChain docs + reference](https://docs.langchain.com/use-these-docs) | Current LangGraph APIs | `claude mcp add --transport http docs-langchain https://docs.langchain.com/mcp` and the same for `reference-langchain https://reference.langchain.com/mcp` | No |
| [shadcn](https://ui.shadcn.com/docs/mcp) | UI components | `npx shadcn@latest mcp init --client claude` | No |
| [Playwright](https://github.com/microsoft/playwright-mcp) | Drive the UI | `claude mcp add playwright -- cmd /c npx @playwright/mcp@latest` | No |
| [Context7](https://github.com/upstash/context7) | Docs for other libraries | `https://mcp.context7.com/mcp` | Free key recommended |
| [MCP Inspector](https://github.com/modelcontextprotocol/inspector) | Test our `/mcp` (M3) | `npx @modelcontextprotocol/inspector` | No |

Skipped: [GitHub MCP](https://github.com/github/github-mcp-server) (needs a token; `git` is enough) and [Postgres MCP Pro](https://github.com/crystaldba/postgres-mcp) (no time to use it).
Newly added servers load in a new session, so none of them blocks the build.

## 5. Timeline

| Time (IST) | Phase | Work | Gate to pass |
|---|---|---|---|
| now to 9:15 | Setup (you) | Actions in section 7 | Model deploys, `az login` works |
| 9:15 to 9:25 | 0. Foundation | Scaffold, agents, hook, contracts (domain types, tool schemas, OpenAPI), CI, first push | CI green |
| 9:25 to 9:40 | 1a. Skeleton deploy | `/health` + empty UI live on Azure | Public URL answers |
| 9:25 to 10:00 | 1b. Build in parallel | backend: seed, auth, eval token, commerce, MCP, simulator. AI: graph, clarify, confirm gate, streaming. UI: all screens against mocks | Unit tests pass, each part reviewed |
| 10:00 to 10:10 | 2. Integrate | Wire UI to API, Playwright flow: sign up, chat, cart, yes, order | End-to-end test passes |
| 10:10 to 10:20 | 3. Evals and deploy | Run 40 intents, fix violations, deploy | No allergen or diet violations |
| 10:20 to 10:30 | 4. Submit | README (test token steps, eval results, live URL), final push | Live URL and MCP Inspector checked |

**Cut rules**
- 9:40 and Azure deploy still failing: build continues locally, one person-blocker is raised with you.
- 9:40 and no Postgres: deploy with SQLite (data resets on restart) and say so in the README.
- 10:00 and UI behind: drop animations and order tracking screen; keep chat and cart.

## 6. Scope, tests and evals

**In:** M1 to M6, G1 (streaming and tool trace).
**Only if time remains:** G3 (live tracking), then G2 (memory). **Out:** all bonus items.

| Part | UI | Unit tests | Evals or contract checks |
|---|---|---|---|
| Auth, profile | yes | hashing, token, ownership | eval-token contract |
| Commerce | cart, orders | filters, ETA, state machine, closed restaurant | API tests |
| MCP server | tool trace | each tool, confirmation expiry and reuse | MCP client run against `/mcp` |
| Guardrails | warnings in cart | every row of the safety table | injection cases |
| Agent | chat | graph nodes with a fake model | 40 intents: task success, violations, tool calls, latency, cost |

Pipeline: lint and types, then backend and frontend tests, then Playwright, then image build, push and deploy.
Evals run by manual trigger, so each push does not spend model credit.

## 7. What I need from you

1. **Model check (R1).** In https://ai.azure.com, create a project and try to deploy a small GPT model (for example `gpt-4.1-mini` or `gpt-5.4-mini`). Tell me the deployment name. Put the endpoint and key in `.env` yourself.
2. **Azure CLI.** It is not installed. Allow `winget install -e --id Microsoft.AzureCLI`, then run `az login` yourself.
3. **Docker Desktop.** Start it; it is installed but not running.
4. **GitHub sign-in.** On the first push a Git Credential Manager window may open; sign in there.
5. **Approve** creating the agent files and the check hook under `.claude/` in this project.
6. **Dataset.** It has to be in the public repo (or the image) to seed the live app. Is committing it allowed by the competition?

## 8. Risks and open points

- **R1.** Claude in Foundry [does not accept student subscriptions](https://learn.microsoft.com/en-us/azure/foundry/foundry-models/how-to/use-foundry-models-claude). Student subscriptions are also limited to the [Free quota tier](https://learn.microsoft.com/en-us/azure/foundry/openai/quotas-limits). I have not confirmed which GPT models your account can deploy; step 1 does. Fallback: a Gemini, Groq or OpenRouter key, with Azure used for hosting only.
- **R2.** Free amounts and region limits for Container Apps and Postgres on your student account are not verified.
- **R3.** 85 minutes is tight. The gates above decide what gets cut.
- **Assumptions to confirm if you know better:** the brief gives no parameter names, so tools use `restaurant_id`, `dish_id`, `quantity`, `confirmation_id`. An eval-token user has no address, so delivery ETA uses the centre of their city's restaurants.
