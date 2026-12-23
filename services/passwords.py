"""Password helpers: temporary-password generation and strength rules."""
import secrets
import string

MIN_LENGTH = 8


def generate_temp_password(length=10):
    """
    Random temporary password (cryptographically secure).
    Always contains an upper-case letter, a lower-case letter, a digit and a
    symbol. Look-alike characters (0/O, 1/l/I) are left out so it can be
    typed from an email without mistakes.
    """
    upper = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    lower = "abcdefghijkmnpqrstuvwxyz"
    digits = "23456789"
    symbols = "@#$%&*!?"
    chars = [secrets.choice(upper), secrets.choice(lower),
             secrets.choice(digits), secrets.choice(symbols)]
    pool = upper + lower + digits + symbols
    chars += [secrets.choice(pool) for _ in range(max(length, MIN_LENGTH) - 4)]
    secrets.SystemRandom().shuffle(chars)
    return "".join(chars)


def password_problem(password):
    """Return a message describing what is wrong with the password, or None."""
    if len(password) < MIN_LENGTH:
        return f"Password must be at least {MIN_LENGTH} characters long."
    if not any(c.isupper() for c in password):
        return "Password must contain an upper-case letter."
    if not any(c.islower() for c in password):
        return "Password must contain a lower-case letter."
    if not any(c.isdigit() for c in password):
        return "Password must contain a digit."
    return None
