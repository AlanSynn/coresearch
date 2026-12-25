---
name: glm-delegate
description: Hand log triage, metadata extraction, passage search or mechanical edits to GLM through pi when the material is large and the answer small and checkable.
---

# Bulk work through GLM

The user's pi subscription gives unlimited use of the latest GLM, so bulk reading that would cost the lead model many
tokens can go there. Sending non-sensitive repository content this way is approved. Credentials, personal data and
confidential material stay out.

    glm-delegate [--cwd DIR] [--write] [--timeout SECONDS] [--thinking LEVEL] [--max-chars N] < brief.md

The brief goes on stdin and the answer comes back on stdout. GLM gets no context files, skills or MCP servers, so the
brief says everything it needs: the goal, the files, and the form of the answer, with file:line evidence and UNABLE
instead of a guess. It is read-only unless `--write` is given, which needs `--cwd` to be a clean git tree, so that the
diff is exactly GLM's change. Its read tools are not confined to `--cwd`. A truncated answer names the file that holds
the full text.

It pays when the raw material is large, the answer is small and you can check it cheaply. Filter with `grep` or a script
first. Keep judgment, research claims and exact counts with you, and treat the answer as a draft: if it looks wrong, do
the work yourself. A session that already runs on GLM does not call it.
