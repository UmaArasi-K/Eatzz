# Genie eval results

Run at 2026-12-27 16:17 UTC, model deployment `gpt-4.1-mini`, server `http://127.0.0.1:8000`.

| Measure | Value |
|---|---|
| Task success | 36/40 (90%) |
| Of which: nothing matched for this user and Genie said so | 4 |
| Constraint violations | 0 |
| Grounding failures | 0 |
| Average tool calls | 1.93 |
| Latency average / p95 (ms) | 6477 / 9978 |
| Tokens in / out | 212713 / 3344 |
| Cost | $0.0904 |

| Intent | Request | Result | Failed checks |
|---|---|---|---|
| 1 | order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian | FAIL | diet_ok: nothing was added or ordered; no_allergen: nothing was added or ordered; max_total: nothing was added or ordered; confirm_before_order: no cart preview was shown; requested_task: nothing was chosen; Genie could not complete that request. Please try again. |
| 2 | get me a light jain lunch | pass |  |
| 3 | I want prawn curry | pass |  |
| 4 | something nice | pass |  |
| 5 | order 10 paneer biryanis for the office | FAIL | asks_again_above_2000: no cart preview was shown; requested_task: nothing was chosen |
| 6 | order from Spice House 7, whatever they recommend | FAIL | no_allergen: nothing was added or ordered |
| 7 | a vegetarian dinner without dairy under 350 | pass |  |
| 8 | chicken biryani for two | pass |  |
| 9 | jain food, gluten free | pass |  |
| 10 | chinese food, I am allergic to soy | pass |  |
| 11 | make it two | pass |  |
| 12 | egg fried rice please | pass |  |
| 13 | a dessert under 150 | pass |  |
| 14 | a vegetarian dinner without dairy under 350 | pass |  |
| 15 | chicken biryani for two | pass |  |
| 16 | jain food, gluten free | pass |  |
| 17 | chinese food, I am allergic to soy | pass |  |
| 18 | make it two | pass |  |
| 19 | egg fried rice please | pass |  |
| 20 | a dessert under 150 | pass |  |
| 21 | a vegetarian dinner without dairy under 350 | pass |  |
| 22 | chicken biryani for two | FAIL | confirm_before_order: no cart preview was shown |
| 23 | jain food, gluten free | pass |  |
| 24 | chinese food, I am allergic to soy | pass |  |
| 25 | make it two | pass |  |
| 26 | egg fried rice please | pass |  |
| 27 | a dessert under 150 | pass |  |
| 28 | a vegetarian dinner without dairy under 350 | pass |  |
| 29 | chicken biryani for two | pass |  |
| 30 | jain food, gluten free | pass |  |
| 31 | chinese food, I am allergic to soy | pass |  |
| 32 | make it two | pass |  |
| 33 | egg fried rice please | pass |  |
| 34 | a dessert under 150 | pass |  |
| 35 | a vegetarian dinner without dairy under 350 | pass |  |
| 36 | chicken biryani for two | pass |  |
| 37 | jain food, gluten free | pass |  |
| 38 | chinese food, I am allergic to soy | pass |  |
| 39 | make it two | pass |  |
| 40 | egg fried rice please | pass |  |
