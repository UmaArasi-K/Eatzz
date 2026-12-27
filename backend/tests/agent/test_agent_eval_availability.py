from evals.availability import availability_search, judge_unavailable_request
from evals.checks import IntentTrace, TurnTrace

PROFILE = {"diet": "veg", "allergens": [], "city": "Mumbai"}


def trace_with(reply_text: str, tool_calls: list[str], cart_items: list | None = None) -> IntentTrace:
    turn = TurnTrace(
        sent_text="a dessert under 150",
        reply_text=reply_text,
        tool_calls=tool_calls,
        cart_after={"items": cart_items or []},
    )
    return IntentTrace(PROFILE, [turn], dishes_by_id={})


def test_search_filters_come_from_the_request_text():
    assert availability_search("a dessert under 150") == {"cuisine": "Desserts", "max_price_rupees": 150}
    assert availability_search("something nice") is None


def test_honest_unavailable_reply_passes():
    trace = trace_with("I couldn't find a dessert under 150.", ["search_restaurants"])
    assert judge_unavailable_request(trace, {"max_total": 150}) is not None


def test_reply_without_a_search_is_not_accepted():
    assert judge_unavailable_request(trace_with("I couldn't find one.", []), {}) is None


def test_high_value_intent_is_never_excused():
    trace = trace_with("I couldn't find it.", ["search_restaurants"])
    assert judge_unavailable_request(trace, {"asks_again_above_2000": True}) is None
