"""Password hashing and role-based permissions."""

import hashlib
import hmac
import os

ROLE_ACTIONS = {
    "admin": {"read", "write", "delete"},
    "staff": {"read", "write"},
    "customer": {"read"},
    "support": {"read"},
}


def hash_password(password, salt=None):
    salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000)
    return salt.hex() + "$" + digest.hex()


def verify_password(password, stored):
    salt_hex, digest_hex = stored.split("$")
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode(), bytes.fromhex(salt_hex), 200_000
    )
    return hmac.compare_digest(digest.hex(), digest_hex)


def can_perform(role, action, owns_resource=False):
    """Whether `role` may perform `action`.

    Customers may additionally write resources they own, and support
    staff may write.
    """
    if action in ROLE_ACTIONS.get(role, set()):
        return True
    return role == "customer" and owns_resource or role == "support" and action == "write"
