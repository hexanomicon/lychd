---
title: Tether
description: How an admitted device reaches a LychD service and which peer and host integration decisions remain open.
icon: material/shield-link-variant-outline
---

# :material-shield-link-variant-outline: Tether

> _A thread drawn taut between two distant thresholds._

!!! summary "Introduction"
    Tether is the planned helper for private connections between LychD services and WireGuard peers. For example, an operator could admit a laptop to Altar. The laptop’s key identifies the peer, and Altar signs in the user. [VPN decision](../../covenants/39-vpn.md)

## Open questions

- Should the first release offer local services to peers, connect to services offered by peers, or support both directions?
- Which peer grants survive a restart or sleep, and how should revocation close an active connection?
- How should each OS start the helper and restrict its local endpoint to the intended Vessel, including when Vessel runs in Podman Machine?
