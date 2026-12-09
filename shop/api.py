"""Request handlers. `current_user` is the authenticated user's row."""

from . import auth, orders


class NotFound(Exception):
    pass


class Forbidden(Exception):
    pass


def view_order(conn, current_user, order_id):
    order = orders.get_order_by_id(conn, order_id)
    if order is None:
        raise NotFound(order_id)
    return order


def list_orders(conn, current_user):
    """The current user's own orders, oldest first."""
    return orders.order_history(conn, current_user["id"])


def refund(conn, current_user, order_id):
    if not auth.can_perform(current_user["role"], "write", owns_resource=True):
        raise Forbidden("refunds are not allowed")
    return orders.refund_order(conn, order_id, current_user["id"])
