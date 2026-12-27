"""Functions the model can ask us to run."""

from langchain.tools import tool

from shop_assistant.shop.catalog import PRICES, STOCK


# ③ Price of one item
# Why: so the model can look up a real price instead of guessing one.
# The docstring below is sent to the model, which uses it to pick the tool.
@tool # Here @tool is used to mark the function as a tool that the model can use to get information about the price
def get_price(item: str) -> str:
    """Get the price in rupees of one shop item."""
    print(f"[6]     inside get_price({item!r})")  # TEMP
    price = PRICES.get(item.lower())
    if price is None:
        return f"We don't sell {item}."
    return f"{item} costs ₹{price}."


# ④ Stock of one item
# Why: a price does not say whether the item can be bought today.
@tool # Here @tool is used to mark the function as a tool that the model can use to get information about the stock
def check_stock(item: str) -> str:
    """Check how many units of one shop item are in stock."""
    print(f"[6]     inside check_stock({item!r})")  # TEMP
    count = STOCK.get(item.lower())
    if count is None:
        return f"We don't sell {item}."
    if count == 0:
        return f"{item} is out of stock."
    return f"{item}: {count} in stock."


# ⑤ Items within a budget
# Why: answers "what can I buy?", where the shopper has no item name yet.
# Sold-out items are left out because they cannot be bought.
@tool
def items_under(budget: int) -> str:
    """List the in-stock shop items that cost at most the budget in rupees."""
    print(f"[6]     inside items_under({budget})")  # TEMP
    found = [f"{item} (₹{price})" for item, price in PRICES.items()
             if price <= budget and STOCK[item] > 0]
    if not found:
        return f"Nothing in stock costs ₹{budget} or less."
    return ", ".join(found)
