# Task completion with subagents

The parent agent owns the conversation, user decisions, and final result. Use a separate subagent for each stage and pass the agreed plan forward.

| Stage | Role | Handoff |
| --- | --- | --- |
| Plan | [Planner](../agents/planner.toml) | User request, required inputs, expected outputs, proposed steps and tools, decisions, and acceptance checks |
| Generate | [Generator](../agents/generator.toml) | Agreed plan and decisions in, changed files and component check results out |
| Evaluate | [Evaluator](../agents/evaluator.toml) | Agreed plan and artifacts in, outcome with evidence for each acceptance check out |

When evaluation fails, send the failed checks and evidence to the planner. Pass its fix plan to the generator after resolving any new decisions with the user. Evaluate the revised artifacts against the agreed acceptance checks. If verification requires unavailable inputs, tools, or permissions, report the blocker and which checks remain unverified.

## Use the roles in Codex

Codex discovers project-scoped custom agents in `.codex/agents/`. The versioned definitions live in [agents/](../agents/). From the project root, copy the definitions into a writable project configuration directory before starting a Codex session. The commands use interactive copying to protect existing definitions. [Codex subagent configuration](https://learn.chatgpt.com/docs/agent-configuration/subagents)

```sh
mkdir -p .codex/agents
cp -i agents/planner.toml agents/generator.toml agents/evaluator.toml .codex/agents/
```

If named custom agents are unavailable but the host can delegate, pass the corresponding `developer_instructions` from each definition to a separate generic subagent.
