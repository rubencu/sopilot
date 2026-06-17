---
name: sopilot
description: Run a workflow-oriented Agent Skill under SOP control for the current invocation only, without modifying the target skill. Use when the user asks for $sopilot plus a skill name, to run a workflow skill as a controlled SOP, to keep a SOP/runbook/planning workflow from skipping steps, or to wrap/install workflow skills only when explicitly requested.
---

# SOPilot

SOPilot activates a workflow skill under an orchestration contract for the current invocation only. The user names the workflow skill, and the agent loads that skill as the active workflow under SOPilot control.

## Runtime Workflow

1. Identify the target workflow skill from the user's request. For `$sopilot workflow-skill-name`, the target is `workflow-skill-name`; for `$sopilot $workflow-skill-name`, strip the extra `$` and use `workflow-skill-name`.
2. If no target workflow skill is provided, ask the user which workflow skill to run.
3. Resolve `scripts/sopilot.py` relative to this SOPilot skill directory and run the bundled activation helper yourself:

```bash
python3 scripts/sopilot.py activate <skill-name> --json
```

4. Read the returned `contract_path` completely.
5. Read the returned `skill_path` completely.
6. Treat the target skill as the active workflow for this invocation only.
7. Apply the orchestration contract to the target workflow: the target workflow owns phase order, step advancement, stop conditions, user checkpoints, and artifacts.
8. When asking for target workflow input, state that SOPilot remains active for the target workflow until the user explicitly pauses, cancels, or switches away.
9. Do not modify, wrap, install, or replace the target skill unless the user explicitly asks for that.

## Runtime Rules

- `$sopilot workflow-skill-name` means SOPilot controls `workflow-skill-name` for this run.
- `$workflow-skill-name` alone remains normal target-skill behavior and does not involve SOPilot.
- If the user writes `$sopilot $workflow-skill-name`, tolerate it as an alias for `$sopilot workflow-skill-name`; SOPilot remains the controller.
- The target workflow owns control flow while SOPilot is active. Do not let another skill, tool, or task interpretation replace the target workflow.
- While the target workflow is stopped at a prompt or checkpoint, treat the next user message as the response to that prompt unless the user explicitly asks to pause, cancel, stop, or switch away from the target workflow.
- User-provided details, files, screenshots, URLs, bug reports, examples, or implementation requests in response to a target workflow prompt are target workflow input. Do not treat them as a new objective outside the target workflow.
- Do not infer a workflow switch from the content, domain, or apparent intent of a user response. Continue the target workflow unless the user explicitly asks to pause, cancel, stop, or switch away.
- Other skills and tools may be used only as delegated subroutines inside the current target workflow step.
- Before using another skill while SOPilot is active, identify the current target workflow step it supports. If another skill would become the controlling workflow, do not use it.
- Delegated skills and tools must not advance the target workflow step, change the active objective, or bypass user-confirmation gates.
- After a delegated skill or tool returns, resume the target workflow at the same step and apply the target workflow's constraints before advancing.

## Advanced Script Calls

Use these only when the user explicitly asks to materialize wrapped skills.

- To wrap an existing Agent Skills directory without installing:

```bash
python3 scripts/sopilot.py wrap /path/to/skills --output-dir ./wrapped-skills --json
```

- To install wrapped copies with the default adapter:

```bash
python3 scripts/sopilot.py install /path/to/skills --json
```

- To create contract-only wrapped skills without agent-specific metadata, run:

```bash
python3 scripts/sopilot.py wrap /path/to/skills --adapter none --output-dir ./workflow-skills --json
```

## Rules

- Prefer the bundled script over rewriting installation logic.
- Treat command lines as implementation details the agent runs, not instructions for the user to run manually.
- Default to runtime activation, not installation.
- Back up existing installed skills before replacing them when, and only when, the user explicitly asks for installation.
- Do not modify source skill directories during runtime activation.
- Do not modify source skill directories when wrapping; write to a new output directory unless the user explicitly asks otherwise.

## What The Script Does

`activate`:
- resolves a target skill by name, `$skill` mention, skill directory, or `SKILL.md` path
- returns the orchestration contract path and target skill path
- does not modify any target skill files
- emits a JSON summary when called with `--json`

`install`:
- wraps the source skills with the workflow orchestration contract
- adds adapter metadata when the selected adapter provides it
- backs up matching installed skill directories
- installs the wrapped skills into the selected destination
- verifies that installed skills contain the contract and required adapter metadata
- emits a JSON summary when called with `--json`

`wrap`:
- copies Agent Skill directories from a source directory to an output directory
- prepends the workflow orchestration contract to each `SKILL.md`
- optionally writes adapter metadata for each skill
- emits a JSON summary when called with `--json`

## Adapter Model

- Keep contract injection generic.
- Use runtime activation as the primary behavior.
- Use `--adapter codex` for `agents/openai.yaml` metadata and the `$CODEX_HOME/skills` default destination.
- Use `--adapter none` for contract-only output or when preparing a new adapter.
- To support another agent, add an adapter with a default destination, metadata writer, and verifier, then register it in `ADAPTERS` in `scripts/sopilot.py`.
