"""Development-only test page and sandbox endpoints, registered when `server.web.debug` is true.

`controller` holds the page and routes, `schemas` the request and result shapes, and
`static/nexus_dev.html` the page itself.
"""

from lychd.api.dev.controller import SandboxPlaygroundController, nexus_dev_page

__all__ = ["SandboxPlaygroundController", "nexus_dev_page"]
