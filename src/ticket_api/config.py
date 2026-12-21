"""Settings from environment variables."""

import os
from dataclasses import dataclass

DEFAULT_LOCAL_KEY = "local-dev-key"


@dataclass(frozen=True)
class Settings:
    api_keys: tuple[str, ...]

    @classmethod
    def from_env(cls) -> "Settings":
        raw = os.environ.get("TICKET_API_KEYS", DEFAULT_LOCAL_KEY)
        keys = tuple(k.strip() for k in raw.split(",") if k.strip())
        if not keys:
            raise ValueError("TICKET_API_KEYS must contain at least one key")
        return cls(api_keys=keys)
