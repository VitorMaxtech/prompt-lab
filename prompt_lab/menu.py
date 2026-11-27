"""The pizzeria menu: the single source of truth for valid ids.

The prompts, the JSON schema and the validator are all generated from this
file (DEVNOTE 03), so adding a flavor here updates all three at once.
"""

PIZZAS: dict[str, str] = {
    "calabresa": "Calabresa",
    "mussarela": "Mussarela",
    "margherita": "Margherita",
    "portuguesa": "Portuguesa",
    "frango_catupiry": "Frango com Catupiry",
    "quatro_queijos": "Quatro Queijos",
    "chocolate": "Chocolate (doce)",
}

DRINKS: dict[str, str] = {
    "coca_2l": "Coca-Cola 2L",
    "coca_lata": "Coca-Cola lata 350ml",
    "guarana_2l": "Guaraná 2L",
    "agua": "Água mineral 500ml",
}

SIZES = ("broto", "grande")

MAX_QUANTITY = 20


def menu_as_text() -> str:
    """The menu as the model sees it in the system prompt."""
    pizzas = "\n".join(f"- {id_}: {name}" for id_, name in PIZZAS.items())
    drinks = "\n".join(f"- {id_}: {name}" for id_, name in DRINKS.items())
    return f"Pizzas (sizes: {', '.join(SIZES)}):\n{pizzas}\n\nDrinks (no size):\n{drinks}"
