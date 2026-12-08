---
title: Snapshots
description: How to recover versioned files and PostgreSQL after a failed update, and when a filesystem snapshot can capture the database.
icon: material/camera-timer
---

# :material-camera-timer: Snapshots

> _Remember the last working revision._

!!! summary "Introduction"
    A failed update can leave the code and database schema at different revisions. Recovering the code may be enough to resume work.

## Requirements

- **Recovery point** — record the exact Jujutsu (`jj`) commit ID and the corresponding PostgreSQL backup ID.
- **Later writes** — keep the current database when it is compatible with the restored code. Restoring an older backup discards later writes and requires an explicit operator decision.

## Decision

Recover code and other versioned files from the recorded `jj` commit. Include any untracked files needed for recovery in a separate backup. [Jujutsu working copy](https://github.com/jj-vcs/jj/blob/main/docs/working-copy.md)

Back up PostgreSQL separately using PostgreSQL’s backup tools. A [filesystem snapshot](../deployments/platform-differences.md) is an optional shortcut if it captures the entire cluster, including WAL and all tablespaces, at one consistent point. [PostgreSQL filesystem backups](https://www.postgresql.org/docs/current/backup-file.html)

Keep the failure report outside the data being restored. Record the error, the revision and backup IDs, and which revision and database are active after recovery.
