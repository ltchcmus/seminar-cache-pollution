# Repository workflow

These rules persist from the user's S0.GIT instruction.

- Finish only the stage explicitly authorized by the user; do not start the next stage automatically.
- Each completed stage must have its own meaningful commit and be pushed to GitHub after its relevant checks succeed. Commit messages must describe the actual changes; never create an empty or fabricated commit.
- Use `feat/research-core` for subsequent core stages. Do not merge that branch into `main` before the integration gate is explicitly authorized.
- Never force-push or rewrite existing history without explicit user authorization. Preserve existing commits and user changes.
- Before publication, inspect tracked changes for secrets, credentials, local environments and inappropriate datasets. Preserve reported measurement evidence under `results/`.
- Report actual commands/check outcomes, commit SHA, push/tracking status and blockers. Do not claim unrun tests, independent QA or official benchmarks.
