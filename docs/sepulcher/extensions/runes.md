---
title: Runes
description: Where Rune files live in the Codex, how LychD validates them together with lychd.toml, how a nested Rune overrides its parent, and how lychd bind registers the managed containers as services.
icon: material/file-cog-outline
---

# :material-file-cog-outline: Runes

> _What is inscribed is what is summoned._

!!! summary "Introduction"
    A Rune is a small TOML file that describes one component, such as a Soulstone or a Portal. The Magus inscribes Runes in the Codex. `lychd bind` reads every Rune with `lychd.toml`, checks that they agree, and registers the services that summon the managed containers.

## Rune directories

Each directory under `runes/` in the [Codex](../../covenants/13-layout.md#shared-layout) holds one kind of Rune, one component per `*.toml` file. The file name is free. The `name` inside the Rune identifies the component.

| Directory | Rune | Schema |
| --- | --- | --- |
| `runes/animators/soulstones/` | A local Animator runtime | `SoulstoneConfig` |
| `runes/animators/portals/` | A remote Animator provider | `PortalConfig` |

`lychd.config.codex.RUNE_SCHEMAS` maps each directory to its schema, which also applies to every folder nested in it. A TOML file anywhere else under `runes/` is an error, so a misplaced Rune is never silently ignored.

### Nested Runes

A Rune in a folder named after another Rune is its child. The child inherits every setting of its parent except `name` and replaces the ones it declares. A list replaces the parent's whole list. Parent and child are separate components, so each needs its own `name`, and its own `port` if both publish one. A child can have children of its own.

??? example "Two Soulstones from one model server"
    `runes/animators/soulstones/qwen.toml` is the parent:

    ```toml
    name = "qwen"
    runtime = "llama.cpp"
    image = "ghcr.io/ggml-org/llama.cpp:server@sha256:..."
    port = 8100
    args = ["-m", "/models/qwen3-4b.gguf", "-c", "8192", "--host", "0.0.0.0", "--port", "8000"]
    devices = ["/dev/dri"]
    ```

    `runes/animators/soulstones/qwen/long.toml` is the child. It keeps the runtime, image and device:

    ```toml
    name = "qwen-long"
    port = 8101
    args = ["-m", "/models/qwen3-4b.gguf", "-c", "65536", "--host", "0.0.0.0", "--port", "8000"]
    ```

    Both lie under `soulstones/`, so both validate as `SoulstoneConfig`. The child is validated after the merge.

### Starter files

`lychd.config.seed.seed_codex` writes `lychd.toml` and one example per Rune directory for `lychd install`. Each setting appears as a comment with its description and default, and settings without a default are marked `Required`. Only `server.database.profile` is active. It selects the PostgreSQL that bind runs. Commented settings follow the defaults of the installed release. The examples end in `.toml.example` and stay inactive until the Magus copies one to a `.toml` file. A rerun creates only missing files.

An Animator `name` uses lowercase letters, digits, and single hyphens, at most 48 characters. It must be unique across Soulstones and Portals, because it becomes part of the service ID, such as `lychd-soulstone-qwen`.

## Soulstone Runes

Every Soulstone runs in a container registered by `lychd bind`, so its Rune needs an `image`, either its own or one inherited from its parent. The names `vessel` and `postgres` belong to other services on the container network.

```python
--8<-- "src/backend/lychd/config/runes/animation.py:soulstone-rune"
```

??? example "A containerized Soulstone"
    ```toml
    name = "qwen"
    runtime = "llama.cpp"
    image = "ghcr.io/ggml-org/llama.cpp:server@sha256:..."
    port = 8100
    args = ["-m", "/models/qwen3-4b.gguf", "--host", "0.0.0.0", "--port", "8000"]
    devices = ["/dev/dri"]
    ```

## Validation

`lychd.config.codex.load_codex` reads `lychd.toml` and every Rune as one configuration. It ignores environment overrides, so the result describes what the files declare. It reports every problem in every file at once, each naming the file and setting:

- a file that cannot be read or is not valid TOML,
- a setting that fails its schema, including unknown keys in any table,
- a Rune outside the known directories,
- a nested Rune whose parent is missing or unreadable,
- an Animator name used twice,
- a host port that two listeners would open: Vessel, PostgreSQL, Soulstones that publish a port, and the Vite server in development mode. A container's internal port does not count.

Collisions are checked among the valid files even when another file has a problem.

`lychd.config.toml.render_toml` writes a settings document or Rune back as TOML. Every setting is preceded by its `Field(description=...)` as a comment, and an unset value appears as a commented-out key. Rendering a default instance documents every default.

## Binding

`lychd bind` turns the validated Codex into registered services in four steps:

1. `lychd.system.containers.deployment.build_deployment` derives engine-neutral `ContainerService` definitions: a job that creates the database, PostgreSQL, a migration job, Vessel, and each Soulstone. It rejects a database `url`, the `memory` profile, and a `host` on another machine, because Vessel always uses this PostgreSQL. It also rejects a role or secret name that would give one container the access of another.
2. `images.pin_local_images` replaces the tag of Vessel's image with the digest of the build on this machine. After a rebuild, the services need another `lychd bind`.
3. A `DeploymentWriter` renders them for one engine. `quadlet.QuadletWriter` writes a `.container` file per service, a `lychd.network` file for the network they share, and a `.volume` file per named volume. A Compose writer can implement the same interface.
4. A `ServiceRegistrar` from `lychd.system.services` registers the files. `systemd.SystemdRegistrar` is the Linux adapter.

### Approvals

Before these steps, `policy.check_policy` compares the Codex with `reactor/policy.toml` in the Crypt, normally `~/.local/share/lychd/reactor/policy.toml`. The operator writes that file by hand. It lies outside the Codex, so a container that can edit a Rune cannot approve its own request. The defaults in `lychd.toml` need no entry, and a missing file approves nothing more. Every Soulstone therefore needs at least its image approved.

```toml
images = ["ghcr.io/ggml-org/llama.cpp"]
ports = [8100]
devices = ["nvidia.com/gpu=all"]
read_only = ["/srv/models"]
read_write = ["/srv/work"]
secrets = ["my_app_key"]
```

| Table | What an entry allows |
| --- | --- |
| `images` | One exact reference, or every version of an image when the entry has no tag or digest |
| `ports` | Listening on that port of the host's loopback address |
| `devices` | A host device, written as in the Rune |
| `read_only` | Mounting exactly that folder with `ro`. Folders inside it need their own entry. |
| `read_write` | Mounting exactly that folder with any options |
| `secrets` | Using the named Podman secret for `server.web.secret_key_secret` or `server.database.password_secret` |

Without an approval, bind changes nothing and names the setting, the value and the table that would allow it. Bind also refuses to mount the policy's folder or the folders with service files as writable, even with an approval. The policy does not limit which addresses a running container can connect to.

### Problems and warnings

If any file is invalid, bind changes nothing and lists every problem. Warnings, such as a downloaded image that is not pinned by digest or a Vessel image that is not built yet, go to stderr. `lychd bind --dry-run` prints the plan without changing a file or service.

### Registration on Linux

Bind owns the `lychd/` subdirectory of Podman's user search path, normally `~/.config/containers/systemd/lychd/`. The search path can be a symbolic link, but not a mount point. It swaps the whole directory and reloads the systemd user manager. A marker file proves ownership, so bind refuses a directory it did not create. It also refuses to run while another file in the search path has the name of a generated one, because Podman would silently use only one of them. The generated files need Podman 5.2 or newer for `NetworkAlias`. Podman searches subdirectories since 4.7.

| Event | Result |
| --- | --- |
| A LychD container is running | Bind refuses and changes nothing, because a running service would no longer match its definition. It prints the command that stops the services. |
| `--force-stop` is set | Bind validates the Codex, stops the running services, then replaces the files. The services stay stopped, and bind prints the command that starts them. |
| The swap or reload fails, or systemd does not load every file | Bind restores the previous files, reloads, and starts the services it stopped |
| Recovery fails too | The error names both failures. Running bind again after fixing the cause completes the registration. |

`lychd unbind` stops and unregisters every service in that directory. The Codex, database files, credentials, images and the Podman network remain.

| Service | Published on host loopback | Notes |
| --- | --- | --- |
| `lychd-vessel` | `server.port` | Runs the local image in `server.web.image`, `localhost/lychd:latest` by default, pinned to the build that bind found. Podman never downloads it. Mounts the Codex read-only at `/config/lychd`, library sources read-only, and work sources read-write at their host paths. Connects as `lychd_runtime`. Reads the application key and that role's password from files under `/run/secrets/`, each named after its Podman secret. It reaches PostgreSQL at `postgres:5432`, whatever `host` and `port` say. Starting it starts PostgreSQL first and waits until that accepts connections. It never starts the migration job. |
| `lychd-provision` | Nothing | Creates the database cluster with the PostgreSQL image, then the roles `lychd_owner` and `lychd_runtime` and the `pgvector` extension, and exits. Fails if the image in `server.database.image` lacks `pgvector`. The only container that receives the administrator password, named by `server.database.password_secret`. It also reads the passwords of both roles. Does nothing once the cluster exists. The cluster gets its final name only when it is complete, so an interrupted job can run again. Runs only when requested. |
| `lychd-migrate` | Nothing | Runs `lychd db prepare` once from Vessel's image and exits. Connects as `lychd_owner`. After the database exists, no other container receives that role's password. Starts PostgreSQL first. Runs only when requested, and a failure is not retried. |
| `lychd-postgres` | `server.database.port` | Stores data in `cluster/` under the Crypt's `postgres/data/`, such as `~/.local/share/lychd/postgres/data/cluster/` on Linux, with any image version. A new major version refuses the old cluster until the operator upgrades it. `UserNS=keep-id` maps the operator to the image's `postgres` user, so the files belong to the operator on the host. Receives no password, and does not start before `lychd-provision` has created the cluster. Other containers reach it as `postgres:5432`. Counts as started once it accepts connections, so `systemctl --user start` waits for that. |
| `lychd-soulstone-<name>` | The Rune's `port`, if set | Mounts the Rune's `mounts`, or `lychd.models_dir` (`~/models` by default) read-only at `/models`. Other containers reach it by its `name` on `container_port`. |

With SELinux enforcing, as on Fedora, containers cannot read unlabelled files in a home directory. Bind relabels the Codex, the database folder and its own setup script for container access. It does not relabel library sources, work sources or model folders, because other programs may use them. For a model folder that only containers use, the operator adds `z` to the Rune's mount, such as `/home/magus/models:/models:ro,z`.

Every generated resource carries the label `app=lychd`. The files contain no `[Install]` section, so registration does not configure autostart. [Service integration](../../covenants/08-services.md#integration)
