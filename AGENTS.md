# AGENTS.md - SOPilot Runtime Guidance

SOPilot is for agents running workflow-oriented Agent Skills. It keeps an explicitly selected workflow skill in control for the current invocation while still allowing normal tools and helper skills inside the active workflow step.

## When To Use SOPilot

Use SOPilot only when the user explicitly invokes it or clearly asks to run a workflow skill under SOPilot control, for example:

```text
$sopilot workflow-skill-name
```

Do not activate SOPilot implicitly for ordinary skill use. Plain `$workflow-skill-name` should behave exactly like the host agent normally runs that skill.

## Runtime Activation

When SOPilot is invoked:

1. Read `skills/sopilot/SKILL.md`.
2. Run the bundled activation helper for the requested target workflow skill:

   ```bash
   python3 skills/sopilot/scripts/sopilot.py activate workflow-skill-name --json
   ```

   If running from the repository root is easier, `python3 scripts/sopilot.py activate workflow-skill-name --json` is equivalent.
3. Read the `contract_path` and `skill_path` returned by the helper.
4. Execute the target workflow skill under SOPilot's orchestration contract.

The `activate` command is read-only. It resolves the target skill and tells the agent which files to load; it does not rewrite, wrap, or reinstall the target skill.

## Active Workflow Rules

While SOPilot is active:

- The target workflow skill owns phase order, step advancement, checkpoints, stop conditions, and artifacts.
- User replies at workflow prompts are workflow input, even if they look like a different task.
- Do not switch workflows unless the user explicitly asks to pause, cancel, stop, or switch away.
- Other tools and skills may be used only as delegated subroutines inside the current workflow step.
- Delegated tools or skills must not advance the workflow step, change the objective, or bypass user-confirmation gates.

If the target workflow asks for missing inputs, ask for those inputs and wait. Do not reinterpret the user's answer as a new standalone objective unless they explicitly end or switch the active workflow.

## Missing Or Ambiguous Targets

If the requested target skill cannot be found, tell the user which skill name could not be resolved and ask for either:

- the correct installed skill name
- a path to a skill directory
- a path to a `SKILL.md` file

If multiple possible target skills match, ask the user which one to use before continuing.

## Advanced Mutation Commands

SOPilot includes `wrap` and `install` utilities for agents or maintainers that need materialized wrapped copies:

```bash
python3 scripts/sopilot.py wrap /path/to/skills --output-dir ./wrapped-skills --json
python3 scripts/sopilot.py install /path/to/skills --json
```

Do not use these commands during normal runtime activation. They write files and are intended only for explicit migration, packaging, or host-adapter testing.

## Repository Map

- `skills/sopilot/SKILL.md`: the Agent Skill instructions an agent loads when `$sopilot` is invoked.
- `skills/sopilot/contracts/workflow-skill-orchestration.md`: the workflow-control contract applied to the target skill.
- `skills/sopilot/scripts/sopilot.py`: the implementation used by agents to resolve, activate, wrap, or install workflow skills.
- `scripts/sopilot.py`: a repository-root convenience wrapper around the skill script.

## Maintaining SOPilot

When changing the SOPilot skill or helper script, keep runtime behavior host-neutral unless the change belongs behind an adapter. Preserve the read-only default for `activate`; permanent skill mutation should remain opt-in through explicit advanced commands.

Basic validation:

```bash
python3 -m py_compile skills/sopilot/scripts/sopilot.py scripts/sopilot.py
python3 /home/rubencu/.codex/skills/.system/skill-creator/scripts/quick_validate.py skills/sopilot
```
