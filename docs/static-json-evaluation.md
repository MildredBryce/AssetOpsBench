# Task-owned verification

This runtime delegates verifier execution to Harbor. Each task supplies independent tests and declares its own correctness criteria. The legacy evaluation runner and CLI have been removed. This change does not introduce benchmark tasks, comparison thresholds or a new scoring policy.
