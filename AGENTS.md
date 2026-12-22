# Swiggy WhatToEat contributor guide

Swiggy WhatToEat is an independent hackathon project for Indian college students. Never imply official Swiggy affiliation.

See the [development guide](README.md) for setup and validation. Implement only the requested phase of the [roadmap](docs/ROADMAP.md).

## Before a change

- Read relevant documentation and inspect existing code before editing. Reuse working components and avoid unnecessary rewrites.
- Check Git status and local instructions. Preserve unrelated edits. Use the current checkout unless the user requests a worktree.
- Identify the [product criterion](docs/PRD.md) and [test cases](docs/TEST_PLAN.md). Use the [architecture](docs/ARCHITECTURE.md) for boundaries, [API](docs/API_SPEC.md) for wire formats, [database plan](docs/DATABASE.md) for persistence and [engine specification](docs/AI_ENGINE.md) for decisions. Consult the [business model](docs/BUSINESS_MODEL.md) before changing metrics.
- Resolve conflicting contracts explicitly. Update affected docs, fixtures and tests together. Record changes to pricing, ranking and permissions with a worked example.

## Implementation rules

- Use strict TypeScript in apps/web and typed Python in apps/api. Generate client types from FastAPI OpenAPI. Keep pricing and ranking in one backend domain layer. Keep route handlers thin.
- Validate inputs on both client and server. Keep credentials server-side. Derive identity from authenticated sessions and check resource ownership on every read and write. Never expose keys, log tokens or commit local environment files. Commit placeholder names only.
- Store currency as integer paise. Enforce hard dietary restrictions and per-order budget caps through checkout. Never fabricate restaurants or menu items with AI. Never implement real payment processing.
- Deterministic demo mode must run without provider credentials. Keep synthetic records isolated and visibly labelled. Never place real orders, charge money or imply live delivery. Never use generated text as catalogue, price or permission data.
- Build reusable mobile-first responsive components with consistent typography and spacing. Support accessible forms, keyboard navigation, meaningful loading and error feedback, retry, empty and success states. No dead buttons. Follow the PRD visual system.
- Commit lockfiles with dependencies. Use reviewed, reversible migrations. Never reset shared data during setup or tests.

## Before handoff

1. Run relevant tests, linting and type checks. Check for broken imports. For documentation changes verify local links and examples.
2. Review the diff for secrets and unrelated files. Document new setup commands and environment requirements.
3. Update the [implementation checklist](docs/ROADMAP.md) for each task. Mark items complete only with evidence.
4. Report features implemented, files changed, checks executed with commands and outcomes, skipped checks, unresolved failures and the recommended next task.
