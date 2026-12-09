---
title: HitL
description: How the Updater handles host CLI approval of configuration and releases, and how browser and passkey approval could use the same flow.
icon: material/account-supervisor-outline
---

# :material-account-supervisor-outline: HitL

> _Read what you seal._

!!! summary "Introduction"
    Vessel can propose configuration or code changes. A new release runs with the service’s assigned privileges and can access the credentials available to that process.

## Requirements

1. **Independent approval** — only the operator can confirm a change, through a channel Vessel cannot control.
2. **Exact revision** — approval covers the copy the operator reviewed. An edited proposal requires a new review.

## Decision

For R1, the operator invokes the Updater from the [protected host installation](13-layout.md#protected-installation). The first operation is [applying a staged Codex edit](12-configuration.md#applying-a-staged-edit). The operator’s host identity authorizes the configuration write. Release installation has its own authorization and approved targets.

For R2, approval binds to the protected copy shown to the operator and its active base revision. The host obtains a fresh approval if either changes. A declined, interrupted, or incomplete installation leaves the previous revision active.

### Installing releases

The host installer handles releases for Reactor and the administrative CLI. A future release operation in the Updater can accept a proposed revision, verify its artifact and provenance, and show the component and exact artifact digest for approval. Approval covers the release and the dependencies and plugins it loads. If a candidate needs to be built from the editable mirror, the build runs separately with no host installation authority. The installer promotes the approved artifact to the protected installation.

The host installer or package manager updates the Updater itself. The command that approves and applies a staged change runs from the installed, protected copy.

### Future browser approval

A future Nexus editor can display the same protected candidate and request approval and activation in one **Save and apply** action. The editor, its scripts, and the approval session belong to an administrative origin outside Vessel’s control. The host verifies the operator and binds the approval to the candidate and base revision. The browser flow uses the same activation path as the CLI.

The administrative origin may use a passkey for operator authentication or for fresh verification on sensitive changes. Passkey verification identifies the operator. The protected editor shows the actual change and the host applies the revision the operator confirmed. The CLI remains available for host-local approval. [WebAuthn](https://www.w3.org/TR/webauthn-3/)
