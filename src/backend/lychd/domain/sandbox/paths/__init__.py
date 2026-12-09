"""Apply the approved profile to paths handled by Vessel.

`policy` defines the approved roots and denials. `guard.check_access` resolves and checks a path.
`files` applies the check to bounded text operations through the host filesystem adapter.
`grants` prepares source-list changes for review and later activation.
"""
