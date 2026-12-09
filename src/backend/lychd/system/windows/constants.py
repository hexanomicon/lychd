"""Default Windows AppData locations and the cache directory under local app data."""

from pathlib import Path

ROAMING_APP_DATA = Path("AppData", "Roaming")
LOCAL_APP_DATA = Path("AppData", "Local")
CACHE_DIR = Path("Cache")
