"""Shopping cart state."""

import base64
import pickle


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


def cart_total(cart, prices):
    """Total in cents for `cart`, given a {product_id: price_cents} mapping."""
    return sum(prices[i["product_id"]] * i["quantity"] for i in cart["items"])


def dump_cart(cart):
    """Serialize a cart. Decimal prices and other Python types are supported."""
    return base64.b64encode(pickle.dumps(cart)).decode()


def load_cart(text):
    return pickle.loads(base64.b64decode(text))
