from app.agent.graph import asks_blocking_question
from app.agent.search_arguments import repair_search_arguments


def test_course_word_becomes_a_cuisine_filter():
    assert repair_search_arguments({"dish_query": "dessert", "max_price_rupees": 150}) == {
        "cuisine": "Desserts",
        "max_price_rupees": 150,
    }


def test_diet_and_meal_words_are_dropped_from_the_dish_query():
    assert repair_search_arguments({"dish_query": "light jain lunch"}) == {}


def test_real_dish_names_are_kept():
    assert repair_search_arguments({"dish_query": "Paneer Biryani"}) == {"dish_query": "paneer biryani"}


def test_order_question_does_not_block_the_confirmation():
    assert not asks_blocking_question("Added 2 biryanis. Would you like to place the order?")


def test_alternative_question_blocks_the_confirmation():
    assert asks_blocking_question("Naan is blocked. Want a lassi instead?")
