"""Request handlers. `current_user` is the authenticated user's row."""

from . import auth, orders


class NotFound(Exception):
    pass


class Forbidden(Exception):
    pass


def view_order(conn, current_user, order_id):
    order = orders.get_order(conn, order_id, current_user["id"])
    if order is None:
        raise NotFound(order_id)
    return order


def refund(conn, current_user, order_id):
    if not auth.can_perform(current_user["role"], "write", owns_resource=True):
        raise Forbidden("refunds are not allowed")
    return orders.refund_order(conn, order_id, current_user["id"])
