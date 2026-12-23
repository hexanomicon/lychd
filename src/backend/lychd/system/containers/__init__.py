"""Describe managed containers once and write them for a container engine.

`definitions` holds the engine-neutral service definitions and the DeploymentWriter interface.
`deployment.build_deployment` derives them from a loaded Codex,
`policy.check_policy` compares the Codex with what the operator approved, and
`images.pin_local_images` fixes the exact build of Vessel's image. `quadlet.QuadletWriter` renders
them as Podman Quadlet files, and `output.replace_directory` publishes the files together.
A Compose writer can implement the same interface.
"""
