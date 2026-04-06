## Project Management Guidelines

* **Core Documentation:** Continuously maintain documentation in docs/ directory. Work on task-related documentation in `docs/<TASK_NAME>/`, maintain at least three key files: `TASK.md` (task description), `REPORT.md` (ideas, findings, charts, and tables), and `STATUS.md` (current task status).
* **Action-Oriented Workflow:** Break work down into manageable tasks. Ensure every task has a clear description,  goal and definition-of-done.
* **Calculations:** Use Python to execute simple numerical and analytical calculations.
* **Delegation:** Delegate tasks to sub-agents whenever possible to preserve your context window and remain focused on the primary objective.
* **Sub-agent Creation:** Use the `subagent-creator` skill to build custom sub-agents for specialized behaviors. Only create sub-agents for reusable patterns or recurring work; do not build them for single, one-off tasks.
* **Python environment:** To run python code, use local environment: `./.venv/`