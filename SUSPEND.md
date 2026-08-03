# Why we drain writeback before suspending

The kernel syncs all filesystems inside the suspend path, and it does that
*before* it disarms the watchdog. If a watchdog is armed with a short timeout —
10 seconds is common — a large dirty-page flush can outlast it. The machine
never finishes suspending: the watchdog fires and hard-resets it, leaving dirty
filesystems behind.

Symptom in the kernel log: the last line is `PM: suspend entry (deep)`, with no
`Filesystems sync:` line after it and no `PM: suspend exit`.

`_drain_writeback()` does the same flush *before* requesting suspend, where
nothing is timing it.
