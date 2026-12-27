from genie_fakes import DINER, FakeShop, ScriptedModel, calls, chat_turn, names, reply_of, says

from app.agent.genie import Genie
from app.agent.graph import DinerContext


def order_script(quantity: int = 2) -> ScriptedModel:
    return ScriptedModel(calls("add_to_cart", dish_id="D0001", quantity=quantity), says("Added."))


async def test_cart_preview_is_built_by_code_and_nothing_is_ordered():
    genie, shop, model = Genie(), FakeShop(), order_script()

    events = await chat_turn(genie, shop, model, "two paneer biryanis")

    assert "awaiting_confirmation" in names(events)
    assert "Total: \u20b9300" in reply_of(events)
    assert shop.placed == []
    assert "place_order" not in model.bound_tool_names
    assert names(events)[-1] == "done"
    assert events[-1][1]["tool_call_count"] == 2
    assert events[-1][1]["input_tokens"] == 10


async def test_plain_yes_places_the_previewed_order_without_asking_the_model():
    genie, shop = Genie(), FakeShop()
    await chat_turn(genie, shop, order_script(), "two paneer biryanis")

    events = await chat_turn(genie, shop, ScriptedModel(), "Yes!")

    assert shop.placed == [{"confirmation_id": "conf-2", "confirm_high_value": False}]
    assert "order_placed" in names(events)


async def test_qualified_yes_is_not_a_yes_and_drops_the_confirmation():
    genie, shop = Genie(), FakeShop()
    await chat_turn(genie, shop, order_script(), "two paneer biryanis")

    await chat_turn(genie, shop, ScriptedModel(says("Which one?")), "yes but less spicy")
    await chat_turn(genie, shop, ScriptedModel(says("There is nothing to confirm.")), "yes")

    assert shop.placed == []


async def test_plain_no_places_nothing():
    genie, shop = Genie(), FakeShop()
    await chat_turn(genie, shop, order_script(), "two paneer biryanis")

    events = await chat_turn(genie, shop, ScriptedModel(), "no")
    await chat_turn(genie, shop, ScriptedModel(says("Nothing pending.")), "yes")

    assert "not placed" in reply_of(events)
    assert shop.placed == []


async def test_high_value_order_needs_two_yeses():
    genie, shop = Genie(), FakeShop(unit_price=300)
    await chat_turn(genie, shop, order_script(10), "ten paneer biryanis")

    first = await chat_turn(genie, shop, ScriptedModel(), "yes")
    assert shop.placed == []
    assert "awaiting_confirmation" in names(first)

    await chat_turn(genie, shop, ScriptedModel(), "yes")
    assert shop.placed == [{"confirmation_id": "conf-10", "confirm_high_value": True}]


async def test_changing_the_cart_replaces_the_pending_confirmation():
    genie, shop = Genie(), FakeShop()
    await chat_turn(genie, shop, order_script(1), "one paneer biryani")
    change = ScriptedModel(
        calls("add_to_cart", dish_id="D0001", quantity=2, set_exact_quantity=True), says("Done.")
    )

    await chat_turn(genie, shop, change, "make it two")
    await chat_turn(genie, shop, ScriptedModel(), "yes")

    assert [order["confirmation_id"] for order in shop.placed] == ["conf-2"]


async def test_stale_confirmation_shows_a_new_preview():
    genie, shop = Genie(), FakeShop()
    await chat_turn(genie, shop, order_script(), "two paneer biryanis")
    shop.place_error = "CONFIRMATION_INVALID: the cart changed"

    events = await chat_turn(genie, shop, ScriptedModel(), "yes")

    assert "awaiting_confirmation" in names(events)
    assert "order_placed" not in names(events)


async def test_memory_is_scoped_to_user_and_thread():
    genie, shop = Genie(), FakeShop()
    await chat_turn(genie, shop, order_script(), "two paneer biryanis")
    other_diner = DinerContext("2", DINER.city, DINER.diet, DINER.allergens, 500)

    other_thread = ScriptedModel(says("Nothing to confirm."))
    await chat_turn(genie, shop, other_thread, "yes", thread_id="t2")
    other_user = ScriptedModel(says("Nothing to confirm."))
    await chat_turn(genie, shop, other_user, "yes", diner=other_diner)

    assert shop.placed == []
    assert len(other_user.prompts[0]) == 2  # system prompt and this message only


async def test_history_is_remembered_within_a_thread():
    genie, shop = Genie(), FakeShop()
    await chat_turn(genie, shop, ScriptedModel(says("Which dish?")), "something nice")
    follow_up = ScriptedModel(says("Looking."))

    await chat_turn(genie, shop, follow_up, "biryani")

    contents = [message.content for message in follow_up.prompts[0]]
    assert "something nice" in contents and "Which dish?" in contents
