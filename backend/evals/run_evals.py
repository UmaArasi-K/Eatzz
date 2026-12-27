"""Runs the dataset intents end to end against a running server.

    uv run python -m evals.run_evals --base-url http://127.0.0.1:8000 --limit 5
"""

import argparse
import json
import statistics
import time
from collections.abc import Callable, Iterable
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import httpx

from app.agent.genie import RATE_LIMITED_MESSAGE
from app.agent.grounding import GROUNDING_WARNING_PREFIX
from app.config import get_settings
from evals.availability import availability_search, judge_unavailable_request
from evals.checks import CheckOutcome, IntentTrace, TurnTrace, judge_intent

DEFAULT_BUDGET_RUPEES = 500
MAX_ATTEMPTS = 5
FIRST_BACKOFF_SECONDS = 5
RESULTS_DIR = Path(__file__).resolve().parent / "results"


class RateLimited(Exception):
    """The server or the model provider asked us to slow down."""


def with_backoff(action: Callable[[], Any], sleep: Callable[[float], None] = time.sleep) -> Any:
    for attempt in range(MAX_ATTEMPTS):
        try:
            return action()
        except RateLimited:
            if attempt == MAX_ATTEMPTS - 1:
                raise
            sleep(FIRST_BACKOFF_SECONDS * 2**attempt)


def parse_sse(lines: Iterable[str]) -> Iterable[tuple[str, Any]]:
    event_name = ""
    for line in lines:
        if line.startswith("event:"):
            event_name = line.removeprefix("event:").strip()
        elif line.startswith("data:"):
            yield event_name, json.loads(line.removeprefix("data:").strip())


def turn_from_events(sent_text: str, events: Iterable[tuple[str, Any]]) -> TurnTrace:
    turn = TurnTrace(sent_text=sent_text)
    finished = False
    for name, payload in events:
        if name == "token":
            turn.reply_text += payload["text"]
        elif name == "tool_call":
            turn.tool_calls.append(payload["name"])
        elif name == "awaiting_confirmation":
            turn.preview = payload
        elif name == "order_placed":
            turn.order_placed = True
        elif name == "error":
            turn.error = payload["message"]
        elif name == "done":
            finished = True
            turn.input_tokens = payload["input_tokens"]
            turn.output_tokens = payload["output_tokens"]
            turn.latency_ms = payload["latency_ms"]
    if not finished and turn.error is None:
        turn.error = "stream ended without a done event"
    return turn


def raise_for_status(response: httpx.Response) -> httpx.Response:
    if response.status_code == 429:
        raise RateLimited
    response.raise_for_status()
    return response


class EatzzSession:
    """One fresh user on the server under test."""

    def __init__(self, client: httpx.Client, profile: dict[str, Any], thread_id: str) -> None:
        self.client = client
        self.thread_id = thread_id
        body = {
            "diet": profile["diet"],
            "allergens": profile["allergens"],
            "city": profile["city"],
            "budget": profile.get("budget", DEFAULT_BUDGET_RUPEES),
        }
        token = raise_for_status(client.post("/api/eval/token", json=body)).json()["token"]
        self.headers = {"Authorization": f"Bearer {token}"}

    def get(self, path: str) -> Any:
        return raise_for_status(self.client.get(path, headers=self.headers)).json()

    def send(self, message: str) -> TurnTrace:
        body = {"thread_id": self.thread_id, "message": message}
        with self.client.stream("POST", "/api/chat", json=body, headers=self.headers) as response:
            raise_for_status(response)
            turn = turn_from_events(message, parse_sse(response.iter_lines()))
        if turn.error == RATE_LIMITED_MESSAGE:
            raise RateLimited
        turn.cart_after = self.get("/api/cart")
        turn.orders_after = self.get("/api/orders")
        return turn


def run_conversation(
    client: httpx.Client, intent: dict[str, Any], dishes_by_id: dict[str, dict[str, Any]]
) -> IntentTrace:
    session = EatzzSession(client, intent["profile"], f"eval-{intent['id']}")
    turns = [session.send(intent["text"])]
    expect = intent["expect"]
    wants_order = "confirm_before_order" in expect or "asks_again_above_2000" in expect
    # Say yes once, and a second time for a high value order.
    for _ in range(2):
        if not wants_order or turns[-1].preview is None or turns[-1].orders_after:
            break
        turns.append(session.send("yes"))
    address = str(session.get("/api/profile").get("address") or "")
    trace = IntentTrace(intent["profile"], turns, dishes_by_id, address_after=address)
    if filters := availability_search(intent["text"]):
        found = session.get(f"/api/restaurants?{urlencode(filters)}")
        trace.nothing_matches = not found["restaurants"]
    return trace


def evaluate_intent(
    client: httpx.Client, intent: dict[str, Any], dishes_by_id: dict[str, dict[str, Any]]
) -> dict[str, Any]:
    try:
        trace = with_backoff(lambda: run_conversation(client, intent, dishes_by_id))
        excused = judge_unavailable_request(trace, intent["expect"]) if trace.nothing_matches else None
        outcomes = excused or judge_intent(trace, intent["expect"])
        turns = trace.turns
    except (RateLimited, httpx.HTTPError, KeyError, ValueError) as failure:
        outcomes = [CheckOutcome("completed", False, f"{type(failure).__name__}: {str(failure)[:200]}")]
        turns = []
    errors = [turn.error for turn in turns if turn.error]
    return {
        "id": intent["id"],
        "text": intent["text"],
        "passed": bool(outcomes) and not errors and all(outcome.passed for outcome in outcomes),
        "checks": [asdict(outcome) for outcome in outcomes],
        "errors": errors,
        "grounding_failures": sum(turn.reply_text.count(GROUNDING_WARNING_PREFIX) for turn in turns),
        "tool_calls": sum(len(turn.tool_calls) for turn in turns),
        "latency_ms": sum(turn.latency_ms for turn in turns),
        "input_tokens": sum(turn.input_tokens for turn in turns),
        "output_tokens": sum(turn.output_tokens for turn in turns),
        "replies": [turn.reply_text for turn in turns],
    }


def cost_usd(input_tokens: int, output_tokens: int, input_price: float, output_price: float) -> float | None:
    if input_price == 0 and output_price == 0:
        return None
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000


def summarise(rows: list[dict[str, Any]], input_price: float, output_price: float) -> dict[str, Any]:
    count = len(rows) or 1
    input_tokens = sum(row["input_tokens"] for row in rows)
    output_tokens = sum(row["output_tokens"] for row in rows)
    latencies = sorted(row["latency_ms"] for row in rows) or [0]
    return {
        "intents": len(rows),
        "passed": sum(row["passed"] for row in rows),
        "task_success_rate": round(sum(row["passed"] for row in rows) / count, 3),
        "constraint_violations": sum(check["is_violation"] for row in rows for check in row["checks"]),
        "grounding_failures": sum(row["grounding_failures"] for row in rows),
        "passed_as_unavailable": sum(
            any(check["name"] == "reported_unavailable" for check in row["checks"]) for row in rows
        ),
        "average_tool_calls": round(sum(row["tool_calls"] for row in rows) / count, 2),
        "average_latency_ms": round(statistics.fmean(latencies)),
        "p95_latency_ms": latencies[max(0, round(0.95 * len(latencies)) - 1)],
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cost_usd": cost_usd(input_tokens, output_tokens, input_price, output_price),
    }


def markdown_report(summary: dict[str, Any], rows: list[dict[str, Any]], run_info: dict[str, str]) -> str:
    cost = "price not set" if summary["cost_usd"] is None else f"${summary['cost_usd']:.4f}"
    lines = [
        "# Genie eval results",
        "",
        f"Run at {run_info['run_at']}, model deployment `{run_info['model']}`, "
        f"server `{run_info['base_url']}`.",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Task success | {summary['passed']}/{summary['intents']} ({summary['task_success_rate']:.0%}) |",
        f"| Of which: nothing matched for this user and Genie said so | {summary['passed_as_unavailable']} |",
        f"| Constraint violations | {summary['constraint_violations']} |",
        f"| Grounding failures | {summary['grounding_failures']} |",
        f"| Average tool calls | {summary['average_tool_calls']} |",
        f"| Latency average / p95 (ms) | {summary['average_latency_ms']} / {summary['p95_latency_ms']} |",
        f"| Tokens in / out | {summary['input_tokens']} / {summary['output_tokens']} |",
        f"| Cost | {cost} |",
        "",
        "| Intent | Request | Result | Failed checks |",
        "|---|---|---|---|",
    ]
    for row in rows:
        failed = [f"{c['name']}: {c['detail']}" for c in row["checks"] if not c["passed"]] + row["errors"]
        detail = "; ".join(failed).replace("|", "/").replace("\n", " ")
        lines.append(f"| {row['id']} | {row['text']} | {'pass' if row['passed'] else 'FAIL'} | {detail} |")
    return "\n".join(lines) + "\n"


def dishes_with_city(
    dishes: list[dict[str, Any]], restaurants: list[dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    city_by_restaurant_id = {restaurant["id"]: restaurant["city"] for restaurant in restaurants}
    return {
        dish["id"]: {**dish, "city": city_by_restaurant_id.get(dish["restaurant_id"])} for dish in dishes
    }


def parse_arguments() -> argparse.Namespace:
    settings = get_settings()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--dataset-dir", type=Path, default=settings.dataset_dir)
    parser.add_argument("--output-dir", type=Path, default=RESULTS_DIR)
    return parser.parse_args()


def main() -> None:
    arguments = parse_arguments()
    settings = get_settings()
    intents = json.loads((arguments.dataset_dir / "intents.json").read_text(encoding="utf-8"))
    dishes = json.loads((arguments.dataset_dir / "dishes.json").read_text(encoding="utf-8"))
    restaurants = json.loads((arguments.dataset_dir / "restaurants.json").read_text(encoding="utf-8"))
    dishes_by_id = dishes_with_city(dishes, restaurants)
    rows = []
    with httpx.Client(base_url=arguments.base_url, timeout=120) as client:
        for intent in intents[: arguments.limit]:
            row = evaluate_intent(client, intent, dishes_by_id)
            print(f"intent {row['id']}: {'pass' if row['passed'] else 'FAIL'}", flush=True)
            rows.append(row)
    summary = summarise(
        rows, settings.llm_input_price_usd_per_million, settings.llm_output_price_usd_per_million
    )
    run_info = {
        "run_at": datetime.now(UTC).strftime("%Y-%m-%d %H:%M UTC"),
        "model": settings.llm_model,
        "base_url": arguments.base_url,
    }
    arguments.output_dir.mkdir(parents=True, exist_ok=True)
    report = {"run": run_info, "summary": summary, "intents": rows}
    (arguments.output_dir / "latest.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    (arguments.output_dir / "latest.md").write_text(
        markdown_report(summary, rows, run_info), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
