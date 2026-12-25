"""The shop's data. A real database would replace this file."""

# ① Prices in rupees: item name -> price
# Why: the model does not know our shop, so prices must come from here.
PRICES = {"shoes": 799, "hat": 399, "bag": 1420, "shorts": 1299, "pants": 1699}

# ② Units in stock (made-up numbers): item name -> count
# Why: 0 means sold out, a missing name means we do not sell it.
STOCK = {"shoes": 12, "hat": 0, "bag": 3, "shorts": 7, "pants": 5}
