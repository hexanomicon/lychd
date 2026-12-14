---
title: Scrolls
description: Nexus view of the Scrolls this instance offers to peers and whether it learns Scrolls from them. Covers who sees each Scroll, x402 prices, minimum notice, learning and privacy settings, the preview of how peers see this instance, how Scrolls differ from Animator capabilities, mockups still needed, and open questions.
icon: material/script-text-outline
---

# :material-script-text-outline: Scrolls

> _Offer only what can be kept._

!!! summary "Introduction"
    Scrolls lists what this instance offers to peers: which Scrolls, to whom, at what price and with how much notice. It also sets whether this instance learns Scrolls from peers, and previews exactly what peers see about it.

!!! note "Design draft"
    No A2A runtime exists yet. Every section below is a proposal for discussion.

## Scrolls, Spells and capabilities

A Scroll is a whole workflow that produces something, such as transcribing a meeting. A Spell is one step of a Scroll. Some Spells are agent work and some are deterministic transformations, but an agent always calls them.

Capabilities belong to Animators, not to A2A. A capability is an option an Animator offers a graph, such as a tool-call set or a provider model. A peer looks at capabilities only to see whether it can run a Scroll's Spells.

## Offered Scrolls

Each row is one Scroll of this instance:

| Column | Shows |
| --- | --- |
| Scroll | Its name, input and output types, and how many Spells it has |
| Visible to | All peers, chosen peers, peers holding a given Sigil, or **Hidden** |
| Price | **Free**, or an x402 price per task |
| Notice | The shortest deadline this instance accepts for it |
| Offer | **On** or **Off** |

A hidden Scroll never appears to peers. Turning a Scroll off stops new requests for it. Tasks already admitted continue.

!!! note "Mockup needed"
    The Scrolls page with four Scrolls: one free for all peers, one priced for two peers, one visible by Sigil, one hidden. Use the Altar shell with Scrolls selected in the Nexus menu.

## Learning

Peers can offer to teach this instance one of their Scrolls, or ask for access to one of its Scrolls. The Magus chooses:

- **Open to learn**: peers holding the `teach:offer` Sigil may offer Scrolls. Each one is installed only after the Magus confirms it.
- **Locked**: no peer may offer Scrolls.

When a taught Scroll needs an Animator this instance lacks, its Spells are flagged before the Magus confirms.

## Privacy

Two more switches decide what peers learn about this instance:

- **Show my Scroll list to peers**: when off, peers see a Scroll only when they already know its name.
- **Share my schedule**: when off, peers must request it, and the Magus decides each time. The [availability dialog](peers.md#availability) sets the same choice.

## As peers see you

The right sidebar previews this instance as peers see it: its name, availability, the Scrolls it offers with their types, price and notice, whether it is open to learn, and how it shares its schedule. The preview is a list the Magus edits from this page, not raw data. Each peer sees only what its Sigils allow.

The same information is served as this instance's A2A Agent Card at `/.well-known/agent-card.json`. Models, Animators, tools, files and users never appear in it.

!!! note "Mockup needed"
    The preview in the right sidebar, with the A2A tab active, showing three offered Scrolls, one with a price.

## Saving

Saving follows the [configuration mode](../../../covenants/12-configuration.md#configuration-modes): changes apply at once, or wait for host approval.

## Open questions

- Who may set prices, and which currency and wallet does x402 use?
- What exactly crosses when a Scroll is taught: its Spells, its prompts, its Animator needs?
- Should visibility also allow groups of peers, or only single peers and Sigils?
