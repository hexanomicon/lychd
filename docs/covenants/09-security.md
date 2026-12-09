---
title: Security
description: How the host protects Reactor, enforces job permissions, and limits access to service secrets. Includes open questions about extensions that request host operations.
icon: material/shield-lock-outline
---

# :material-shield-lock-outline: Security

> _Guard what the host will execute._

!!! summary "Introduction"
    Vessel may need to edit code, launch jobs, and call authenticated services. A compromised Vessel could read service secrets or change what Reactor runs.

## Requirements

1. **Protected deployment** — the host controls Reactor, Updater, the administrative CLI, and their executable and dependency paths. Installed service definitions and host operation grants remain under host control. Vessel must be unable to change or replace any of them.
2. **Service secrets** — each service receives only the secrets it needs. Keep secrets outside the access granted to untrusted jobs. When a secret must stay private from Vessel, a separate trusted service holds it and restricts what callers can do with it.
3. **Human approval** — the host activates changes to the protected deployment and to the active Codex in locked mode after [the operator approves the revision](25-hitl.md#decision).
4. **Job permissions** — each layer enforces its part of the same approved [job profile](../sepulcher/processes.md#service-and-job-profiles). A job may narrow its grants. Refuse launch if a required restriction is stale, unsupported, or cannot be verified where the job will run.
5. **Revocation** — withdrawing a grant must also remove that access from [running jobs and their descendants](../sepulcher/processes.md#withdrawing-access).

## Decision

For R1, run Reactor, Updater, and administrative CLI commands from the [protected installation](13-layout.md#protected-installation). The host protects their executable and dependency paths, import search paths, and parent directories against replacement by Vessel. Use separate OS identities and permissions, or a sandbox, to limit what Vessel can write and which host control endpoints it can reach. An unsandboxed Vessel running as the operator can exercise that account’s service-manager and updater permissions. Keep those permissions with a separate identity when they must remain outside Vessel’s reach. Vessel requests approved operations through the [Reactor endpoint](10-privilege.md#decision).

### Configuration approval

For R1, Reactor and the service manager use protected launch definitions, referenced code, and grants in both [configuration modes](12-configuration.md#configuration-modes). The Codex is locked by default. The operator can select writable mode through host deployment tooling for the next start. A compromised Vessel in writable mode can change the Codex that Vessel consumes. The host controls the mode and uses approved inputs for privileged launches.

For R3, locked mode protects the active Codex and its parent directory from Vessel. Vessel can write proposals in `shared/`. The host treats proposals as unapproved input until the operator confirms the displayed revision through the [approval channel](25-hitl.md#decision). [Protected installation](13-layout.md#protected-installation)

### Job enforcement

For R4, Vessel checks the operations it handles. The deployment writer, Coffin launcher, and proxy translate the profile into [mounts, sandbox rules, and request checks](../sepulcher/processes.md#service-and-job-profiles). The launcher checks the restrictions actually in force before starting a job in an existing Vessel or Tomb.

Under R5, the proxy closes sessions that still grant access after revocation. The launcher [stops the process tree](../sepulcher/processes.md#withdrawing-access) if it cannot verify that revocation took effect.

### SELinux

SELinux can further restrict Linux processes and containers. If a profile relies on it, verify that the kernel is in `Enforcing` mode and that SELinux enforces the required rules for the workload’s domain. In `Permissive` mode, SELinux only logs violations. [SELinux modes](https://docs.redhat.com/en/documentation/red_hat_enterprise_linux/7/html/selinux_users_and_administrators_guide/sect-security-enhanced_linux-introduction-selinux_modes)

### Network access

Keep PostgreSQL and Soulstone ports off the LAN unless the operator chooses to expose them. Other local processes can reach a host loopback listener. Configure PostgreSQL to authenticate Vessel’s database role from the expected connection source in `pg_hba.conf`. [PostgreSQL client authentication](https://www.postgresql.org/docs/current/auth-pg-hba-conf.html)

Vessel’s sandbox profile allows the [service connections](08-services.md#networking) it needs. A delegated job may connect to a service only if its own approved profile permits it.

### Credential access

For R2, treat API keys, database passwords, bearer tokens, and signing keys as service secrets. Give each service the minimum access its operations require. The operator can replace a [credential file](13-layout.md#protected-installation) during rotation. A read-only mount prevents writes and lets the recipient read the value.

When a trusted Vessel uses a secret directly, code loaded into that process shares its access. This includes dependencies, plugins, and tools. Source review and profiling inform whether the operator trusts a release. Isolation depends on the permissions actually enforced where the code runs.

Keep secret values out of prompts, tool results, errors, and logs. `SecretStr` masks ordinary printed output. File tools must deny reads of protected credential files. Run untrusted tool code in a separate process whose profile prevents it and its descendants from reading those files, inheriting secrets, or inspecting the memory of services that hold them. [Untrusted scripts](../sepulcher/processes.md#untrusted-scripts) · [Approval for changes to trusted code](25-hitl.md#decision)

When Vessel must be unable to read a secret, keep it in a separate trusted service. A [Coffin around Vessel](../sepulcher/coffin.md#sandbox-modes) or a separate OS service identity can prevent access to the secret files and the other service’s memory. For sensitive secrets or a Vessel that modifies its own code, prefer this separation. Verify that the policy applies to the actual processes and their descendants.

The [Nexus security status](../altar/nexus/index.md#security-status) can report the consumer and access mode of known secrets. Report effective isolation only when the host can verify it. Displayed status contains no credential values, connection strings, or environment dumps.

Direct Portal access is the default for a trusted Vessel that isolates untrusted jobs. For a protected Portal, only the trusted proxy receives the token. Keep it outside Vessel’s readable paths and environment. The proxy’s callers must be unable to retrieve the token or change where the proxy sends it. A containerized proxy uses the runtime’s service-level secret grant for R2. Podman can deliver a secret as a file or environment variable. Docker Compose mounts a secret for the services granted access, and Docker Swarm grants secrets to selected services. [Podman secrets](https://docs.podman.io/en/latest/markdown/podman-run.1.html#secret-secret-opt-opt) · [Compose secrets](https://docs.docker.com/compose/how-tos/use-secrets/) · [Swarm secrets](https://docs.docker.com/engine/swarm/secrets/)

The proxy applies R2 through [provider-scoped grants](40-proxy.md#decision). A compromised caller can still use any operation its grant permits, including calls that spend provider credit.

## Open questions

- **Extensions and host privileges** — Which extensions may run inside Vessel, and which need a separate process and identity to request host operations? Code loaded into Vessel can use its Reactor grants. Open source makes review possible, and profiling observes the code paths exercised during a run. Malicious behavior can escape both checks. Admission criteria remain open, including how LychD verifies that an installed build matches the reviewed source and how the host enforces grants per extension. Reactor checks each request against the approved caller, operation, and target. [Software verification](https://csrc.nist.gov/pubs/ir/8397/final) · [Host privileges](10-privilege.md#requirements)
- Which credential stores should a machine service support before anyone logs in?
- When restoring on a new host or under a different account, how does the operator recover or rotate the credentials needed to open the [restored database](07-snapshots.md#decision)?
