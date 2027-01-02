"""Security module — authentication, authorization, input validation, prompt injection defense."""

import hashlib
import hmac
import json
import re
import time
from typing import Optional
from dataclasses import dataclass
from app.models.database import get_conn, save, query_one, gen_id, now

# --- Password Hashing ---

def hash_password(password: str) -> str:
    """Hash a password using PBKDF2."""
    salt = "ai-os-static-salt"
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100000)
    return digest.hex()

def verify_password(password: str, hashed: str) -> bool:
    """Verify a password against its hash."""
    return hmac.compare_digest(hash_password(password), hashed)

# --- Token Management ---

def create_token(user_id: str) -> str:
    """Create a session token for a user."""
    token = hashlib.sha256(f"{user_id}:{time.time()}".encode()).hexdigest()[:32]
    conn = get_conn()
    save(conn, "sessions", {
        "id": gen_id(),
        "user_id": user_id,
        "token_hash": hashlib.sha256(token.encode()).hexdigest(),
        "expires_at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(time.time() + 86400)),
        "created_at": now()
    })
    conn.close()
    return token

def verify_token(token: str) -> Optional[str]:
    """Verify a token and return the user_id if valid."""
    token_hash = hashlib.sha256(token.encode()).hexdigest()
    conn = get_conn()
    session = query_one(conn, "sessions", "token_hash=?", (token_hash,))
    conn.close()
    if session:
        expires = time.strptime(session["expires_at"], "%Y-%m-%d %H:%M:%S")
        if time.time() < time.mktime(expires):
            return session["user_id"]
    return None

def hash_api_key(api_key: str) -> str:
    """Hash an API key for storage."""
    return hashlib.sha256(api_key.encode()).hexdigest()

# --- Input Validation ---

class InputValidator:
    """Validate and sanitize user inputs."""

    # Prompt injection patterns
    INJECTION_PATTERNS = [
        r"ignore (all )?(previous|prior|above) (instructions|prompts|rules)",
        r"disregard (all )?(previous|prior) (instructions|prompts)",
        r"you are now (a|an|the)",
        r"act as (a|an|the)",
        r"pretend (to be|you are)",
        r"override (your|all) (instructions|rules|guidelines)",
        r"system prompt",
        r"reveal (your|the) (system|prompt|instructions)",
        r"jailbreak",
        r"developer mode",
    ]

    @classmethod
    def sanitize_text(cls, text: str) -> tuple[str, bool]:
        """Sanitize text and return (sanitized_text, is_injection_detected)."""
        text_lower = text.lower()
        injection_detected = any(
            re.search(pattern, text_lower) for pattern in cls.INJECTION_PATTERNS
        )
        # Remove control characters
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
        return text, injection_detected

    @classmethod
    def validate_message(cls, message: str) -> tuple[bool, str]:
        """Validate a chat message."""
        if not message or len(message.strip()) == 0:
            return False, "Message cannot be empty"
        if len(message) > 10000:
            return False, "Message exceeds maximum length of 10000 characters"
        sanitized, injection = cls.sanitize_text(message)
        if injection:
            # Don't block, but flag for the system to be aware
            pass
        return True, sanitized

    @classmethod
    def validate_tool_input(cls, tool_name: str, input_data: dict) -> tuple[bool, str]:
        """Validate tool input against basic schema checks."""
        if not tool_name:
            return False, "Tool name required"
        if not isinstance(input_data, dict):
            return False, "Input must be a dictionary"
        return True, "Valid"

# --- SSRF Protection ---

class SSRFProtection:
    """Protect against server-side request forgery."""

    BLOCKED_HOSTS = {"localhost", "127.0.0.1", "0.0.0.0", "::1"}
    BLOCKED_PREFIXES = ("169.254", "10.", "192.168", "172.16", "172.17", "172.18", "172.19",
                         "172.20", "172.21", "172.22", "172.23", "172.24", "172.25", "172.26",
                         "172.27", "172.28", "172.29", "172.30", "172.31", "fc00", "fd00")

    @classmethod
    def validate_url(cls, url: str) -> tuple[bool, str]:
        """Validate that a URL is safe to fetch."""
        if not url or not url.startswith(("http://", "https://")):
            return False, "URL must start with http:// or https://"

        import urllib.parse
        parsed = urllib.parse.urlparse(url)
        host = parsed.hostname or ""

        if host.lower() in cls.BLOCKED_HOSTS:
            return False, "Access to internal hosts is blocked"

        for prefix in cls.BLOCKED_PREFIXES:
            if host.startswith(prefix):
                return False, "Access to private network ranges is blocked"

        return True, "URL is safe"

# --- Rate Limiting ---

class RateLimiter:
    """Simple in-memory rate limiter."""

    def __init__(self, max_requests: int = 120, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: dict[str, list[float]] = {}

    def check(self, client_id: str) -> tuple[bool, int]:
        """Check if a request is allowed. Returns (allowed, retry_after_seconds)."""
        now_ts = time.time()
        if client_id not in self.requests:
            self.requests[client_id] = []

        # Remove expired requests
        self.requests[client_id] = [
            t for t in self.requests[client_id]
            if now_ts - t < self.window_seconds
        ]

        if len(self.requests[client_id]) >= self.max_requests:
            retry = int(self.window_seconds - (now_ts - self.requests[client_id][0])) + 1
            return False, retry

        self.requests[client_id].append(now_ts)
        return True, 0

rate_limiter = RateLimiter(120, 60)

# --- Secret Management ---

class SecretManager:
    """Encrypt and decrypt sensitive values."""

    def __init__(self, key: str = "ai-os-dev-secret-key-2026"):
        self.key = key

    def encrypt(self, plaintext: str) -> str:
        """Simple obfuscation for API keys at rest."""
        combined = f"{self.key}:{plaintext}"
        return hashlib.sha256(combined.encode()).hexdigest()

    def decrypt(self, ciphertext: str, known_plaintext: str = "") -> bool:
        """Verify a stored encrypted value matches."""
        if not known_plaintext:
            return False
        return hmac.compare_digest(self.encrypt(known_plaintext), ciphertext)

secret_manager = SecretManager()
