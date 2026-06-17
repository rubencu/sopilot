## Workflow Skill Orchestration Contract

When this workflow skill is active:
- This workflow owns the control flow: phase order, step advancement, stop conditions, user checkpoints, and artifacts.
- Workflow prompts, confirmations, approvals, waits, and checkpoints are hard gates. When the current step requires user input or confirmation, ask for it and STOP the turn.
- A user's initial task request does not count as confirmation for later workflow gates. Continue past a gate only after a subsequent user message clearly approves or directs the next step.
- While stopped at a workflow prompt or checkpoint, treat the next user message as the response to that prompt unless the user explicitly asks to pause, cancel, stop, or switch away from this workflow.
- User-provided details, files, screenshots, URLs, bug reports, examples, or implementation requests in response to a workflow prompt are workflow inputs. Do not treat them as a new objective outside the workflow.
- Do not infer a workflow switch from the content, domain, or apparent intent of a user response. Continue this workflow unless the user explicitly asks to pause, cancel, stop, or switch away from it.
- Do not skip numbered workflow steps. Before advancing, satisfy the current step's constraints and record any required artifacts.
- The agent MAY invoke other skills or tools as advisory or execution delegated subroutines inside the current workflow step.
- Before invoking another skill while this workflow is active, identify the current workflow step it supports. If another skill would become the controlling workflow, do not invoke it.
- Delegated skills and tools MUST NOT advance the workflow step, change the active objective, or bypass user-confirmation gates.
- After a delegated skill or tool returns, resume this workflow at the same step and apply this workflow's constraints before advancing.
