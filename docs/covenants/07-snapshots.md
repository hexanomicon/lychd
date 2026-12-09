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

1. **Recovery point** — record the exact Jujutsu (`jj`) commit ID and the corresponding PostgreSQL backup ID.
2. **Later writes** — keep the current database when it is compatible with the restored code. Restoring an older backup discards later writes and requires an explicit operator decision.

## Decision

Recovery uses the `jj` commit from R1 for code and other versioned files. A separate backup holds any untracked files needed for recovery. [Jujutsu working copy](https://github.com/jj-vcs/jj/blob/main/docs/working-copy.md)

PostgreSQL’s backup tools provide a separate recovery path for R2. A [filesystem snapshot](../deployments/platform-differences.md) is an optional shortcut if it captures the entire cluster, including WAL and all tablespaces, at one consistent point. [PostgreSQL filesystem backups](https://www.postgresql.org/docs/current/backup-file.html)

The failure report stays outside the restored data. It records the IDs from R1, the error, and which revision and database are active after recovery.
