# Recover a durable append-only run journal

A run journal stores one UTF-8 JSON object per newline-terminated record. Each object contains exactly two keys, seq and event. Sequence numbers start at integer 1 and increase by one. An event is a JSON object. Preserve the public functions in journal.py. The path may be a pathlib.Path or a string.

read_events(path) returns the ordered event objects. A missing or empty file represents an empty journal. Ignore all bytes following the last newline, even if they form valid JSON. A malformed committed record (including a blank line, invalid UTF-8, invalid shape, a Boolean sequence, or a gap/duplicate) raises ValueError.

append_event(path, event) returns the assigned sequence. Validate the committed prefix and new event before modifying any bytes. Remove a torn tail, including a tail containing invalid UTF-8, then append exactly one newline-terminated record. Preserve prior committed bytes verbatim. A rejected append leaves the file byte-for-byte intact. Writes are serialized by the caller. Successful appends must flush and fsync the file before returning.
