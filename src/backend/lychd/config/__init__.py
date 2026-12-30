"""Read user configuration with settings.get_settings and save a TOML document with settings.save_settings.

While Vessel runs, settings.LiveSettings notices changes to the file and settings.update_sources saves shared paths.

The settings module defines the top-level tables. The server module describes
the [server] table, db builds its SQLAlchemy configuration, and jobs configures
its queue worker. The execution module validates the configured launcher, limits, and command catalog.
The components module builds HTTP middleware and logging configures diagnostic output.
The toml module handles atomic file replacement after caller validation.
The unique module checks reservations shared by settings and rune declarations.
"""
