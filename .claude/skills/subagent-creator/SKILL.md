---
name: developing-subagents
description: Use when creating custom subagent definitions for Claude Code — writing agents.md files with frontmatter, system prompts, tool restrictions, hooks, memory, and skills configuration
---

# Developing Subagents

Create specialized AI subagents as Markdown files with YAML frontmatter. Each subagent runs in its own context with a custom system prompt, specific tool access, and independent permissions.

**Core principle:** One focused responsibility per subagent. The description field determines when Claude delegates — make it specific enough for automatic routing.

## When to Use

- Need a reusable specialist agent for a specific task type
- Want to isolate verbose operations (tests, logs, exploration) from main context
- Need tool restrictions or permission boundaries
- Want persistent cross-session memory for an agent role

**Don't use when:**
- Task is one-off (just use Task tool directly with a prompt)
- Need nested delegation (subagents cannot spawn subagents)
- Need multi-agent coordination (use agent teams instead)

## Subagent File Structure

Files live in one of these locations (highest priority first):

| Location | Scope | Priority |
|:--|:--|:--|
| `--agents` CLI flag (JSON) | Current session only | 1 (highest) |
| `.claude/agents/` | Current project | 2 |
| `~/.claude/agents/` | All projects | 3 |
| Plugin `agents/` dir | Where plugin enabled | 4 (lowest) |

Same-name agents: higher-priority location wins.

### Minimal File

```markdown
---
name: my-agent
description: Use when [specific triggering conditions]
---

You are a [role]. When invoked:
1. [First action]
2. [Second action]
3. Report findings
```

### Full Configuration

```yaml
---
name: my-agent
description: Use when [triggering conditions]
tools: Read, Grep, Glob, Bash
disallowedTools: Write, Edit
model: sonnet
permissionMode: default
maxTurns: 25
skills:
  - api-conventions
  - error-handling-patterns
memory: user
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./scripts/validate.sh"
---

System prompt body here. This is the ONLY prompt the subagent receives
(plus basic environment details). It does NOT get the full Claude Code
system prompt.
```

## Frontmatter Reference

| Field | Required | Description |
|:--|:--|:--|
| `name` | Yes | Lowercase letters and hyphens only |
| `description` | Yes | When Claude should delegate. Start with "Use when..." |
| `tools` | No | Allowlist. Inherits all if omitted. See tools section |
| `disallowedTools` | No | Denylist, removed from inherited/specified list |
| `model` | No | `sonnet`, `opus`, `haiku`, or `inherit` (default) |
| `permissionMode` | No | `default`, `acceptEdits`, `dontAsk`, `delegate`, `bypassPermissions`, `plan` |
| `maxTurns` | No | Max agentic turns before stopping |
| `skills` | No | Skills injected into context at startup (full content, not just available) |
| `memory` | No | `user`, `project`, or `local`. Enables persistent memory directory |
| `hooks` | No | Lifecycle hooks scoped to this subagent |

## Tools Configuration

### Available Tools

All Claude Code internal tools: `Read`, `Write`, `Edit`, `Bash`, `Glob`, `Grep`, `Task`, `WebFetch`, `WebSearch`, `NotebookEdit`, plus any MCP tools.

### Restricting Subagent Spawning

For agents running as main thread via `claude --agent`:

```yaml
# Only allow spawning specific subagents
tools: Task(worker, researcher), Read, Bash

# Allow spawning any subagent
tools: Task, Read, Bash

# Omit Task entirely = cannot spawn subagents
tools: Read, Bash
```

Note: Subagents cannot spawn other subagents regardless of config.

### Disabling Specific Subagents

In settings or CLI:
```json
{ "permissions": { "deny": ["Task(Explore)", "Task(my-agent)"] } }
```

## Model Selection

| Model | Use for |
|:--|:--|
| `haiku` | Fast lookups, simple validation, high-volume tasks |
| `sonnet` | Balanced capability/speed, code analysis, most tasks |
| `opus` | Complex reasoning, architecture decisions |
| `inherit` | Same as main conversation (default) |

## Memory Configuration

Gives subagent a persistent directory that survives across conversations.

| Scope | Location | Use when |
|:--|:--|:--|
| `user` | `~/.claude/agent-memory/<name>/` | Learnings across all projects (recommended default) |
| `project` | `.claude/agent-memory/<name>/` | Project-specific, shareable via VCS |
| `local` | `.claude/agent-memory-local/<name>/` | Project-specific, not in VCS |

When enabled: subagent gets instructions + first 200 lines of `MEMORY.md` in its memory dir. Read/Write/Edit auto-enabled.

Add memory instructions in the system prompt:
```markdown
Update your agent memory as you discover patterns, key decisions,
and architectural insights. Write concise notes about what you found.
```

## Hooks

### In Frontmatter (scoped to subagent)

```yaml
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "./scripts/validate.sh"
  PostToolUse:
    - matcher: "Edit|Write"
      hooks:
        - type: command
          command: "./scripts/lint.sh"
  Stop:
    - hooks:
        - type: command
          command: "./scripts/cleanup.sh"
```

Hook commands receive JSON via stdin with `tool_input`. Exit code 2 blocks the operation.

### In settings.json (main session events)

```json
{
  "hooks": {
    "SubagentStart": [{ "matcher": "db-agent", "hooks": [{"type": "command", "command": "./setup.sh"}] }],
    "SubagentStop": [{ "hooks": [{"type": "command", "command": "./cleanup.sh"}] }]
  }
}
```

## Writing Effective Descriptions

The description is how Claude decides when to delegate. Get this wrong and the agent never fires — or fires at wrong times.

```yaml
# BAD: Too vague
description: Helps with code

# BAD: Summarizes workflow (Claude may follow description instead of reading prompt)
description: Reviews code by running git diff then checking each file for issues

# GOOD: Specific triggering conditions only
description: Use when reviewing code for quality, security, and maintainability after changes

# GOOD: Proactive delegation
description: Expert code reviewer. Use proactively after writing or modifying code
```

## Writing System Prompts

The body IS the system prompt. Keep it focused:

1. **Role** — One sentence establishing identity
2. **Workflow** — Numbered steps for what to do when invoked
3. **Criteria** — What to look for / how to evaluate
4. **Output format** — Exactly what to report back

Subagents receive ONLY this prompt + basic environment info. They do NOT inherit the main Claude Code system prompt or conversation context.

## Foreground vs Background

- **Foreground**: Blocks main conversation. Permission prompts pass through. Use for interactive work.
- **Background**: Runs concurrently. Permissions pre-approved at launch. MCP tools unavailable. Use for independent research.

Resume a completed subagent to continue its work with full context preserved.

## Common Mistakes

| Mistake | Fix |
|:--|:--|
| Agent never triggers | Make description more specific with concrete symptoms |
| Agent does too much | Narrow `tools` list, focus system prompt |
| Agent lacks context | Provide full task text in prompt, don't make it read files |
| Agent permission errors | Set `permissionMode` or pre-approve tools |
| Agent can't remember | Add `memory: user` for cross-session learning |
| Duplicate agents | Higher-priority location wins; check with `/agents` |
| Background agent fails | Resume in foreground for interactive permission prompts |

## Quick Checklist

- [ ] `name`: lowercase-with-hyphens only
- [ ] `description`: starts with "Use when..." or includes "Use proactively"
- [ ] `tools`: minimal set needed (principle of least privilege)
- [ ] `model`: appropriate for task complexity
- [ ] System prompt: role + workflow + criteria + output format
- [ ] Test: invoke explicitly first, then verify automatic delegation
