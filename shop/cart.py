"""Shopping cart state."""

import json


def new_cart(owner):
    return {"owner": owner, "items": []}


def add_item(cart, product_id, quantity=1):
    if quantity < 1:
        raise ValueError("quantity must be at least 1")
    for item in cart["items"]:
        if item["product_id"] == product_id:
            item["quantity"] += quantity
            return cart
    cart["items"].append({"product_id": product_id, "quantity": quantity})
    return cart


def dump_cart(cart):
    return json.dumps(cart, sort_keys=True)


def load_cart(text):
    return json.loads(text)
