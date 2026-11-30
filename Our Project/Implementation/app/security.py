"""Password hashing and QR attendance tokens (REQ-AUTH-07, REQ-ATT-03)."""
import hashlib
import hmac
import math
import secrets
import time

_ALGORITHM = "pbkdf2_sha256"
_ITERATIONS = 240_000


def hash_password(password: str) -> str:
    """Return a salted PBKDF2 hash; plaintext passwords are never stored."""
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), _ITERATIONS).hex()
    return f"{_ALGORITHM}${_ITERATIONS}${salt}${digest}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algorithm, iterations, salt, digest = stored.split("$")
    except ValueError:
        return False
    if algorithm != _ALGORITHM:
        return False
    candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), int(iterations)).hex()
    return hmac.compare_digest(candidate, digest)


def new_qr_secret() -> str:
    return secrets.token_hex(32)


def qr_window(interval_seconds: int, now: float | None = None) -> int:
    return math.floor((time.time() if now is None else now) / interval_seconds)


def make_qr_token(session_id: int, secret: str, window: int) -> str:
    """Token shown on the classroom screen; it changes every QR interval."""
    signature = hmac.new(secret.encode(), f"{session_id}:{window}".encode(), hashlib.sha256).hexdigest()[:16]
    return f"{session_id}.{window}.{signature}"


def parse_qr_token(token: str) -> tuple[int, int, str] | None:
    parts = token.strip().split(".")
    if len(parts) != 3 or not parts[0].isdigit() or not parts[1].isdigit():
        return None
    return int(parts[0]), int(parts[1]), parts[2]


def qr_token_is_valid(token: str, session_id: int, secret: str, interval_seconds: int,
                      now: float | None = None) -> bool:
    """Accept the current token and the one just before it, so a scan at the change-over still works."""
    parsed = parse_qr_token(token)
    if parsed is None or parsed[0] != session_id:
        return False
    current = qr_window(interval_seconds, now)
    if parsed[1] not in (current, current - 1):
        return False
    return hmac.compare_digest(make_qr_token(session_id, secret, parsed[1]), token.strip())


def distance_meters(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two points (haversine)."""
    radius = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))
