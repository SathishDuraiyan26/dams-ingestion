"""app/config/config_manager.py
================================
Loads configuration from default_config.yaml,
then merges any environment variable overrides on top.

This mirrors how dams-ingestion-dev does it:
  src/config/config_manager.py  →  app/config/config_manager.py
"""

import os
from pathlib import Path

import yaml
from dotenv import load_dotenv

load_dotenv()

# Path to the YAML config next to this file
_CONFIG_PATH = Path(__file__).parent / "default_config.yaml"


class ConfigManager:
    """Singleton config loader.

    Usage:
        from app.config.config_manager import config_manager
        host = config_manager.get("server.host")
        db   = config_manager.get_config()["database"]
    """

    def __init__(self):
        self._config: dict = {}
        self._load()

    # ── Loading ───────────────────────────────────────────────────────────────

    def _load(self) -> None:
        """Read YAML file and apply env-var overrides."""
        with open(_CONFIG_PATH, "r") as f:
            self._config = yaml.safe_load(f) or {}
        self._apply_env_overrides()

    def _apply_env_overrides(self) -> None:
        """Environment variables override YAML values.

        Convention (same as DAMS):
          APP__SERVER__HOST=localhost  →  config["server"]["host"] = "localhost"
        Double-underscore (__) used as nesting separator.
        """
        for key, value in os.environ.items():
            if key.startswith("APP__"):
                parts = key[5:].lower().split("__")  # strip "APP__", split levels
                target = self._config
                for part in parts[:-1]:
                    target = target.setdefault(part, {})
                target[parts[-1]] = value

    # ── Access ────────────────────────────────────────────────────────────────

    def get_config(self) -> dict:
        """Return the full config dict."""
        return self._config

    def get(self, key_path: str, default=None):
        """Get a nested config value using dot-notation.

        Example:
            config_manager.get("server.port")        → 8000
            config_manager.get("database.name")      → "smartdocs"
            config_manager.get("missing.key", "N/A") → "N/A"
        """
        keys = key_path.split(".")
        value = self._config
        for k in keys:
            if not isinstance(value, dict):
                return default
            value = value.get(k, default)
            if value is default:
                return default
        return value


# ── Singleton instance (import this everywhere) ───────────────────────────────
config_manager = ConfigManager()
