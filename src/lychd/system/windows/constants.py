"""Windows AppData locations relative to the user profile."""

from pathlib import Path

ROAMING_APP_DATA = Path("AppData", "Roaming")
LOCAL_APP_DATA = Path("AppData", "Local")
