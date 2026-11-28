# Proposed corrections

| ID | Proposed patch | Owner retest |
|---|---|---|
| T-001 | `reproducers/T-001.patch` adds each matched control to the recovery-summary source paths, preserving first-seen order and avoiding duplicates when a control references itself. Recovery summary claim IDs derive from those paths. | Regenerate summary and claims in a fresh derived-output copy. For a nonzero scan, resolve both run IDs and recompute all windows. Exercise self-controls, missing controls and multiple repeats. Inspect other exports using recovery as an input for the same omission. |
| T-002 | `reproducers/T-002.patch` checks for the mapping, its expected layer/figure entries, expected image files and receipt count when verifying a completed evaluation. The verifier is also used before plotting, so receipt-aware handling matters. | Run both clean generation and completed-tree verification. Remove a mapping or one image from disposable copies, verify rejection, and test a raw-only tree at the earlier pipeline stage. As follow-up hardening, seal rendered files in a digest inventory if detecting content-only changes is required. |

Both patches are review artifacts. `git apply --check` verifies that their contexts match RC1. Behavioral validation of a fix requires an owner-approved new candidate. The findings concern derived evidence. If a change affects only lineage and completion checks, the original raw pilot can be re-audited and derivatives regenerated. Any change to measurement or experimental semantics requires a fresh assessment of affected pairs.
