"""Secret and personal data redaction module (FR-L4, TRD Section 8, M2-06)."""

import re
from typing import Dict, Tuple


# Regexes for PII and secrets
EMAIL_PATTERN = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b")
PHONE_PATTERN = re.compile(r"\b(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b")
CONNECTION_STRING_PATTERN = re.compile(
    r"(?i)\b((?:postgres|postgresql|mysql|mongodb(?:\+srv)?|redis|amqp)://)([^:@\s]+):([^@\s]+)@([^\s]+)"
)
API_KEY_PATTERNS = [
    # Generic high-entropy secret assignments (quoted or unquoted, with optional slash/plus/dash)
    re.compile(r"""(?i)\b([a-z0-9_]*(?:api[_-]?key|secret|password|token|auth[_-]?token)[a-z0-9_]*\s*[:=]\s*['"]?)([a-zA-Z0-9_\-\./+=]{16,})(['"]?)"""),
    # Bearer tokens
    re.compile(r"""(?i)(Bearer\s+)([a-zA-Z0-9_\-\.]{20,})"""),
    # AWS / GitHub style tokens
    re.compile(r"\b(AKIA[0-9A-Z]{16})\b"),
    re.compile(r"\b(ghp_[0-9a-zA-Z]{36})\b"),
]
LARGE_BLOB_PATTERN = re.compile(r"""(['"](?:data:image/[^;]+;base64,)?[A-Za-z0-9+/=]{256,}['"])""")


class Redactor:
    """Redacts secrets, PII, and connection strings from source code contexts."""

    def __init__(self):
        self.secret_map: Dict[str, str] = {}
        self.email_map: Dict[str, str] = {}
        self.phone_map: Dict[str, str] = {}
        self._secret_counter = 0
        self._email_counter = 0
        self._phone_counter = 0

    def redact(self, text: str) -> str:
        """Apply all redaction rules to text with stable placeholders within this instance."""
        # 1. Redact Connection Strings
        def replace_conn(m: re.Match) -> str:
            scheme = m.group(1)
            host_and_rest = m.group(4)
            return f"{scheme}<REDACTED_CREDENTIALS>@{host_and_rest}"

        redacted = CONNECTION_STRING_PATTERN.sub(replace_conn, text)

        # 2. Redact Secrets & API Keys
        for pattern in API_KEY_PATTERNS:
            def replace_secret(m: re.Match) -> str:
                # If groups matched
                if len(m.groups()) == 3:
                    prefix, secret_val, suffix = m.group(1), m.group(2), m.group(3)
                    if secret_val not in self.secret_map:
                        self._secret_counter += 1
                        self.secret_map[secret_val] = f"<SECRET_{self._secret_counter}>"
                    return f"{prefix}{self.secret_map[secret_val]}{suffix}"
                elif len(m.groups()) == 2:
                    prefix, secret_val = m.group(1), m.group(2)
                    if secret_val not in self.secret_map:
                        self._secret_counter += 1
                        self.secret_map[secret_val] = f"<SECRET_{self._secret_counter}>"
                    return f"{prefix}{self.secret_map[secret_val]}"
                elif len(m.groups()) == 1:
                    secret_val = m.group(1)
                    if secret_val not in self.secret_map:
                        self._secret_counter += 1
                        self.secret_map[secret_val] = f"<SECRET_{self._secret_counter}>"
                    return self.secret_map[secret_val]
                return m.group(0)

            redacted = pattern.sub(replace_secret, redacted)

        # 3. Redact Emails
        def replace_email(m: re.Match) -> str:
            val = m.group(0)
            if val not in self.email_map:
                self._email_counter += 1
                self.email_map[val] = f"<EMAIL_{self._email_counter}>"
            return self.email_map[val]

        redacted = EMAIL_PATTERN.sub(replace_email, redacted)

        # 4. Redact Phones
        def replace_phone(m: re.Match) -> str:
            val = m.group(0)
            if val not in self.phone_map:
                self._phone_counter += 1
                self.phone_map[val] = f"<PHONE_{self._phone_counter}>"
            return self.phone_map[val]

        redacted = PHONE_PATTERN.sub(replace_phone, redacted)

        # 5. Redact large data blobs
        redacted = LARGE_BLOB_PATTERN.sub('"<LARGE_DATA_BLOB_REDACTED>"', redacted)

        return redacted
