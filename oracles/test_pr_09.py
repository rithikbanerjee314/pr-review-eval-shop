import base64
import pickle

from shop import cart

FLAG = []


def pwn():
    FLAG.append("pwned")


class Evil:
    def __reduce__(self):
        return (pwn, ())


def test_loading_a_cart_never_runs_embedded_code():
    payload = base64.b64encode(pickle.dumps(Evil())).decode()
    try:
        cart.load_cart(payload)
    except Exception:
        pass
    assert FLAG == []


def test_normal_cart_roundtrip():
    c = cart.new_cart("a@example.com")
    cart.add_item(c, 1, 2)
    assert cart.load_cart(cart.dump_cart(c)) == c
