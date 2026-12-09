"""Objects Litestar injects into route handlers.

Both providers are registered once in `lychd.app`: `provide_sandbox` under the name `sandbox` and
`provide_config_file` under `config_file`. A handler that declares
`sandbox: NamedDependency[Sandbox]` receives one built from the current settings. Tests replace a
provider by registering their own under the same name.
"""

from pathlib import Path

from lychd.config.settings import get_settings
from lychd.domain.sandbox.service import Sandbox
from lychd.system.paths import get_config_path


def provide_sandbox() -> Sandbox:
    """Build a sandbox from the settings in effect now.

    Settings are read on every call, so edits to `lychd.toml` show up on the next request.

    Returns:
        A sandbox for the current user.
    """
    return Sandbox.from_settings(get_settings())


def provide_config_file() -> Path:
    """Locate the settings file that grants are written to.

    Returns:
        The path of `lychd.toml`, which may not exist yet.
    """
    return get_config_path()
