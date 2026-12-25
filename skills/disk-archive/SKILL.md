---
name: disk-archive
description: Archive, back up, move or restore large data with verified Dropbox uploads, recorded in ~/archive-log. Use when freeing disk space or retiring old artifacts.
---

# Disk archive

On the user's Mac, every archive, backup, move, removal and restore is recorded in the archive log, `~/archive-log/`.
Read `~/archive-log/README.md` first and follow its procedure. Use its tool, `~/archive-log/tools/archive_log.py`,
instead of writing new archive scripts. A project's own instructions may name its root, keep list and holds; the
record still goes to the archive log.

- Keep an active working set: source code, essential dependencies, recent working data, and artifacts required by ongoing workflows.
- Aggressively archive large obsolete, inactive, reproducible, or unlikely-to-be-referenced artifacts. Treat generated outputs, renders, builds, intermediate files, old releases, and old session caches as archive candidates by default.
- Check code, configurations, scripts, running processes, and current handoffs for active references before moving anything. Historical references need restoration notes; active dependencies must remain available.
- Upload directly with `dbxcli` to the Dropbox project folder named in the archive log's `config.json`, organized by project, date and task. Avoid staging archive copies in a locally synced Dropbox directory or keeping redundant workspace/cache copies.
- Never upload credentials, secrets, sensitive private data, or restricted third-party datasets without explicit authorization. The tool holds them by default; release a hold only with the user's approval for that data.
- Upload first. Verify remote revisions and byte sizes, and the content hash or a streamed read-back SHA-256. Recheck local inputs for changes and open handles before removing only the verified, inactive local copies. Never infer inactivity from age alone.
- Write nothing about archives outside `~/archive-log/`: no dated archive folders or index files in the home directory. An operation's scripts, path lists and logs go in its record's `work/` folder, temporary tars in `~/archive-log/tmp/`. Record work the tool does not do, such as a move to another disk or a removal, with `archive_log.py new` and `close`.
- An operation is done when its record is closed and mirrored and `archive_log.py check` reports 0 problems. Restore with `find` and `restore`, which never overwrite.
- Do not assume local Mac paths or Dropbox access on remote clusters. Measure actual free-space changes; APFS clones and shared extents make logical archived bytes different from physical bytes recovered.
