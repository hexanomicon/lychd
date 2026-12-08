---
title: Differences
description: Compare service startup, networking, logs, storage, and sandboxing on Linux, macOS, and Windows. Find the integration questions still open.
icon: material/compare-horizontal
---

# :material-compare-horizontal: Differences

> _Each host answers the same summons in its own tongue._

!!! summary "Introduction"
    These are the design targets for each OS. The exact macOS and Windows registration procedures and the native sandbox backends still need verification.

| Integration | Linux with systemd | macOS | Windows |
| --- | --- | --- | --- |
| [User directory layout](../covenants/13-layout.md#user-directories) | XDG config, data, and cache roots | Application Support for config and data, Caches for cache | Roaming AppData for config, Local AppData for data and cache |
| [Filesystem snapshots](../covenants/07-snapshots.md#decision) (optional) | [Btrfs subvolume snapshot](https://btrfs.readthedocs.io/en/latest/btrfs-subvolume.html) on Btrfs storage | [APFS volume snapshot](https://support.apple.com/en-ca/guide/disk-utility/dskuf82354dc/mac) | [Volume Shadow Copy Service (VSS)](https://learn.microsoft.com/en-us/windows-server/storage/file-server/volume-shadow-copy-service) on a supported volume |
| Reactor at login | systemd user service | launchd LaunchAgent | Task Scheduler logon task |
| Reactor before login | User service with lingering enabled | System LaunchDaemon | Auto-start Windows service |
| [Native Vessel and managed PostgreSQL](../sepulcher/reactor.md#starting-vessel) | Separate user services | Separate launchd jobs | User processes on a personal installation, demand-start services on a machine installation |
| [Native Soulstone switching](../sepulcher/reactor.md#switching-soulstones) | Units with [`Conflicts=` and `After=` or `Before=`](https://www.freedesktop.org/software/systemd/man/latest/systemd.unit.html#Conflicts=) | Reactor starts and stops processes | Reactor starts and stops processes |
| [Managed containers](../covenants/08-services.md#integration) (preferred) | Podman Quadlets under host systemd | Podman Quadlets under systemd in Podman Machine | Podman Quadlets under systemd in Podman Machine |
| [Networking between host and container](../covenants/08-services.md#networking) | Podman connects the container network to the Linux host | Podman Machine forwards connections between macOS and the Linux VM | Podman Machine forwards connections between Windows and the Linux VM |
| [Native Coffin candidates](../sepulcher/coffin.md#backends-to-evaluate) | nono with Landlock, or bubblewrap | nono with Seatbelt | MXC ProcessContainer, or an AppContainer launcher |
| [SELinux](../covenants/09-security.md#selinux) (optional) | Host kernel can confine native services and containers | Linux VM workloads only, if the guest enforces SELinux | Linux VM workloads only, if the guest enforces SELinux |
| Registration rights | User units under the operator’s account | User LaunchAgent or [admin-approved LaunchDaemon](https://developer.apple.com/documentation/servicemanagement/smappservice) | User logon task or [admin-installed service with delegated control](https://learn.microsoft.com/en-us/windows/win32/services/service-security-and-access-rights) |
| Native logs | systemd journal | Rotated files per component, significant events in Unified Logging | Rotated files per component, significant events in Windows Event Log |

For a rootless Linux bind mount, Podman’s `--userns=keep-id` maps the invoking user’s UID and GID to the same IDs in the container. With Podman Machine, those IDs belong to the Linux VM account. Access to a desktop directory also depends on how it is shared with the VM. [Podman user namespaces and mounts](https://docs.podman.io/en/stable/markdown/podman-run.1.html)

Choose the snapshot mechanism for the filesystem that holds PostgreSQL’s data. A Podman Machine volume may live inside the Linux VM even when the desktop uses APFS or NTFS.

For a container calling a native service, Podman normally supplies `host.containers.internal` through the host gateway on Linux and through Podman Machine’s DNS on macOS and Windows. Whether the container can reach a service bound only to host loopback depends on the network backend. [Podman host addressing](https://docs.podman.io/en/stable/markdown/podman-run.1.html)

On macOS and Windows, a failed start or model switch produces a system event with the path to the component’s detailed log. For containers on all three platforms, the engine’s logging driver handles output and retention.

When a job runs under a Coffin inside a Linux container, it needs a Linux backend on all three hosts. See [job execution modes](../sepulcher/processes.md#execution-modes).

## Open questions

- [Service installation and VM startup before login](../covenants/08-services.md#open-questions)
- [How Reactor identifies a client across account and VM boundaries](../covenants/10-privilege.md#open-questions)
- [Credential access before login and after restoring on another host](../covenants/09-security.md#open-questions)
- [Native sandbox and proxy support to verify on each OS](../sepulcher/coffin.md#backends-to-evaluate)
- [Tether startup, local endpoint, and peer grants](../sepulcher/aspects/tether.md#open-questions)
