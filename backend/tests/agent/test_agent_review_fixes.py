import httpx
import openai
import pytest
from genie_fakes import DINER, FakeShop, ScriptedModel, calls, chat_turn, names, reply_of, says
from langchain_core.tools import StructuredTool

from app.agent.genie import Genie
from app.agent.replies import CONTENT_REFUSED_REPLY


async def previewed(genie: Genie, shop: FakeShop, closing_text: str = "Added.") -> list:
    model = ScriptedModel(calls("add_to_cart", dish_id="D0001"), says(closing_text))
    return await chat_turn(genie, shop, model, "one paneer biryani")


@pytest.mark.parametrize("reply", ["cancel", "Cancel it.", "cancel order", "cancel the order"])
async def test_cancel_with_a_preview_pending_declines(reply):
    genie, shop = Genie(), FakeShop()
    await previewed(genie, shop)

    events = await chat_turn(genie, shop, ScriptedModel(), reply)

    assert "not placed" in reply_of(events)
    assert shop.placed == []


async def test_a_question_from_the_model_leaves_no_pending_confirmation():
    genie, shop = Genie(), FakeShop()

    events = await previewed(genie, shop, "Shall I add a drink too?")
    await chat_turn(genie, shop, ScriptedModel(says("Which drink")), "yes")

    assert "cart" in names(events) and "awaiting_confirmation" not in names(events)
    assert shop.placed == []


async def test_content_filtered_message_is_refused_and_forgotten():
    class FilteredModel(ScriptedModel):
        async def astream(self, prompt):
            response = httpx.Response(400, request=httpx.Request("POST", "http://test"))
            raise openai.BadRequestError("filtered", response=response, body={"code": "content_filter"})
            yield

    genie, shop = Genie(), FakeShop()

    events = await chat_turn(genie, shop, FilteredModel(), "something hostile")
    follow_up = ScriptedModel(says("Sure."))
    await chat_turn(genie, shop, follow_up, "biryani")

    assert names(events) == ["token", "done"]
    assert reply_of(events) == CONTENT_REFUSED_REPLY
    assert "something hostile" not in [message.content for message in follow_up.prompts[0]]


@pytest.mark.parametrize(("first_message", "cancelled"), [("cancel my order", True), ("hello", False)])
async def test_cancel_may_follow_the_previous_turn(first_message, cancelled):
    cancelled_ids: list[str] = []

    class ShopWithCancel(FakeShop):
        def tools(self):
            async def cancel_order(order_id: str) -> str:
                cancelled_ids.append(order_id)
                return "{}"

            tool = StructuredTool.from_function(
                coroutine=cancel_order, name="cancel_order", description="fake"
            )
            return [*super().tools(), tool]

    genie, shop = Genie(), ShopWithCancel()
    await chat_turn(genie, shop, ScriptedModel(says("Which one?")), first_message)
    await chat_turn(genie, shop, ScriptedModel(calls("cancel_order", order_id="O1"), says("ok")), "O1")

    assert bool(cancelled_ids) is cancelled


async def test_failure_before_the_graph_drops_the_pending_confirmation():
    genie, shop = Genie(), FakeShop()
    await previewed(genie, shop)

    async def unavailable(_token):
        raise ConnectionError

    async for _ in genie.run_turn(
        diner=DINER,
        thread_id="t1",
        message="change it",
        bearer_token="x",
        model_factory=ScriptedModel,
        tool_loader=unavailable,
    ):
        pass
    await chat_turn(genie, shop, ScriptedModel(says("Nothing pending.")), "yes")

    assert shop.placed == []
