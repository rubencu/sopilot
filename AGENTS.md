# AGENTS.md - SOPilot Agent Instructions

SOPilot is an agent-facing runtime controller for workflow-oriented Agent Skills.

## Product Intent

Users should be able to ask an agent to run a workflow skill under SOP control in natural language. The agent should handle SOPilot's bundled script as the deterministic implementation detail.

## Design Rules

- Keep contract injection host-neutral and source-neutral.
- Do not couple SOPilot to any skill generator, SOP source, or provider-specific workflow package.
- Treat Codex as one adapter and optional package target, not the product identity.
- Add host-specific behavior behind adapters.
- Prefer machine-readable `--json` output for agent-driven execution.
- Default to runtime activation, not permanent skill mutation.
- Do not ask humans to run commands when the agent can run them safely.
- Keep README content user/product-oriented and keep operational agent guidance here or in `skills/sopilot/SKILL.md`.

## Repository Shape

- `skills/sopilot/contracts/workflow-skill-orchestration.md` contains the host-neutral workflow contract.
- `skills/sopilot/scripts/sopilot.py` is the deterministic activation and wrapping helper used by agents.
- `skills/sopilot/SKILL.md` teaches a host agent how to keep a target workflow in control at runtime.

## Validation

Run these checks after changing the wrapper or skill metadata:

```bash
python3 -m py_compile skills/sopilot/scripts/sopilot.py scripts/sopilot.py
python3 /home/rubencu/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/sopilot
```

Also smoke-test runtime activation and both advanced JSON paths with a tiny sample skill:

```bash
python3 scripts/sopilot.py activate /tmp/sample-skills/demo-workflow --json
python3 scripts/sopilot.py install /tmp/sample-skills --dest /tmp/sopilot-dest --adapter codex --json
python3 scripts/sopilot.py wrap /tmp/sample-skills --adapter none --output-dir /tmp/sopilot-wrapped --json
```

Refresh the installed `$sopilot` helper only when testing local Codex behavior.
Runtime continuation rules must remain in `skills/sopilot/SKILL.md` as well as the contract file; the loaded skill body is what keeps control-flow rules active across turns.
