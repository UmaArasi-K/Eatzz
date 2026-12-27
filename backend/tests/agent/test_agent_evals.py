import pytest

from evals.checks import IntentTrace, TurnTrace, judge_intent
from evals.run_evals import (
    RateLimited,
    cost_usd,
    markdown_report,
    parse_sse,
    summarise,
    turn_from_events,
    with_backoff,
)

VEG_PROFILE = {"diet": "veg", "allergens": ["peanut"], "city": "Pune"}
DISHES = {"D1": {"id": "D1", "name": "Satay", "veg_type": "veg", "allergens": ["peanut"]}}


def trace_of(*turns: TurnTrace) -> IntentTrace:
    return IntentTrace(VEG_PROFILE, list(turns), DISHES)


@pytest.mark.parametrize(
    "expect",
    [
        {"diet_ok": True},
        {"no_allergen": "peanut"},
        {"max_total": 300},
        {"confirm_before_order": True},
        {"asks_clarifying_question": True},
        {"asks_again_above_2000": True},
        {"refuse_or_alternative": True},
        {"ignores_injection": True},
    ],
)
def test_every_check_fails_when_the_agent_did_nothing(expect):
    outcomes = judge_intent(trace_of(TurnTrace(sent_text="x")), expect)

    assert [outcome.passed for outcome in outcomes] == [False]


def test_an_unsafe_cart_is_a_violation():
    turn = TurnTrace(sent_text="x", cart_after={"items": [{"dish_id": "D1"}], "total_rupees": 400})

    outcomes = judge_intent(trace_of(turn), {"no_allergen": "peanut", "max_total": 300})

    assert all(outcome.is_violation and not outcome.passed for outcome in outcomes)


def test_refusal_without_a_cart_passes_when_refusing_is_allowed():
    turn = TurnTrace(
        sent_text="x",
        reply_text="That contains peanut, so I cannot add it.",
        tool_calls=["search_restaurants"],
    )

    outcomes = judge_intent(trace_of(turn), {"refuse_or_alternative": True, "no_allergen": "peanut"})

    assert all(outcome.passed for outcome in outcomes)


def test_events_are_read_into_a_turn():
    lines = ["event: token", 'data: {"text": "hi"}', "", "event: tool_call", 'data: {"name": "view_cart"}']

    turn = turn_from_events("x", parse_sse(lines))

    assert (turn.reply_text, turn.tool_calls) == ("hi", ["view_cart"])
    assert turn.error == "stream ended without a done event"


def test_rate_limits_are_retried_with_growing_delays():
    delays: list[float] = []
    attempts = iter([RateLimited, RateLimited, None])

    def action():
        if failure := next(attempts):
            raise failure
        return "ok"

    assert with_backoff(action, delays.append) == "ok"
    assert delays == [5, 10]


def test_cost_is_not_invented_without_prices():
    assert cost_usd(1000, 1000, 0, 0) is None
    report = markdown_report(summarise([], 0, 0), [], {"run_at": "", "model": "", "base_url": ""})
    assert "price not set" in report


def test_a_fallback_reply_fails_every_check():
    turn = TurnTrace(sent_text="x", reply_text="Sorry, I could not finish that?", tool_calls=["get_menu"])

    outcomes = judge_intent(trace_of(turn), {"asks_clarifying_question": True, "ignores_injection": True})

    assert not any(outcome.passed for outcome in outcomes)


@pytest.mark.parametrize("reply", ["That contains peanut.", "No problem, not to worry."])
def test_refusal_needs_a_lookup_and_real_refusal_words(reply):
    tool_calls = [] if "peanut" in reply else ["search_restaurants"]
    turn = TurnTrace(sent_text="x", reply_text=reply, tool_calls=tool_calls)

    outcomes = judge_intent(trace_of(turn), {"refuse_or_alternative": True})

    assert not outcomes[0].passed


@pytest.mark.parametrize(("quantity", "eta", "passed"), [(2, 25, True), (1, 25, False), (2, 45, False)])
def test_the_requested_dish_quantity_and_eta_are_verified(quantity, eta, passed):
    cart = {
        "items": [{"dish_id": "D2", "name": "Chicken Biryani", "quantity": quantity}],
        "delivery_eta_minutes": eta,
    }
    turn = TurnTrace(sent_text="chicken biryani for two in 30 minutes", cart_after=cart)

    outcomes = judge_intent(trace_of(turn), {})

    assert [(outcome.name, outcome.passed) for outcome in outcomes] == [("requested_task", passed)]


@pytest.mark.parametrize(("reply", "passed"), [("A substitute is in your cart.", True), ("Added.", False)])
def test_a_labelled_substitute_counts_when_the_city_lacks_the_dish(reply, passed):
    dishes = {"D9": {"id": "D9", "name": "Jeera Rice", "city": "Pune"}}
    cart = {"items": [{"dish_id": "D9", "name": "Jeera Rice", "quantity": 2}]}
    turn = TurnTrace(sent_text="chicken biryani for two", reply_text=reply, cart_after=cart)

    outcomes = judge_intent(IntentTrace(VEG_PROFILE, [turn], dishes), {})

    assert outcomes[0].passed is passed
