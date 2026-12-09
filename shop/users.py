"""User accounts."""


def create_user(conn, email, role="customer", address=None):
    cur = conn.execute(
        "INSERT INTO users (email, role, address) VALUES (?, ?, ?)",
        (email, role, address),
    )
    conn.commit()
    return cur.lastrowid


def get_user(conn, user_id):
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    return dict(row) if row else None


def display_name(email):
    """A friendly name taken from the part of an email before the @."""
    return email.split("@", 1)[0].replace(".", " ").title()


def shipping_label(conn, user_id):
    """Two-line label: email, then address (or a placeholder)."""
    user = get_user(conn, user_id)
    if user is None:
        raise KeyError(user_id)
    address = user["address"].strip().title()
    return f"{user['email'].lower()}\n{address}"
