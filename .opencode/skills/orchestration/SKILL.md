---
name: orchestration
description: Task delegation and recovery using beads issue tracking
license: MIT
compatibility: opencode
metadata:
  version: "1.0.0"
  requires_beads_plugin: true
---

## What I Do

- Guide agents through beads-based task delegation and recovery
- Auto-detect incomplete tasks on session start with recovery prompts
- Use structured comments for detailed progress tracking
- Maximize beads storage for full context persistence

## Delegation Protocol

1. **Create Issue**: `/bd-create "Task title" --type task --description "Complete context including requirements, output location, and expected deliverables"`
2. **Invoke Subagent**: Use Task tool with issue ID included for proper integration
3. **Monitor Progress**: `/bd-show <issue_id>` to view status and structured comments

## Progress Reporting (Structured Comments)

Subagents update with structured JSON comments for detailed tracking:

```json
{
  "phase": "research|verification|writing|editing",
  "progress": "percentage_complete",
  "current_action": "specific_task_being_done",
  "milestones": ["completed_items"],
  "blockers": "issues_encountered_or_null",
  "output_location": "where_results_will_be_saved",
  "estimated_completion": "time_remaining_or_null"
}
```

## Recovery Process (Auto-Detect on Startup)

Automatically runs on session start:

1. **Query incomplete delegations**: `bd list --status in_progress --type task --json`
2. **Evaluate each task**: Check age, recovery_count, and context
3. **Present recovery UI**:
   ```
   Found 3 incomplete delegations from previous session:

   ┌──────────────────────────────────────────┐
   │ bd-451: Research on [topic]        │
   │    Started: 30 minutes ago                 │
   │    Status: in_progress                  │
   │    Recovery count: 0                       │
   │    [Redispatch] [Skip] [Mark Ready]    │
   ├──────────────────────────────────────────┤
   │ bd-452: Verify claim [X]           │
   │    Started: 2 hours ago                   │
   │    Status: blocked                          │
   │    Recovery count: 1                       │
   │    [Review] [Skip] [Mark Ready]        │
   ├──────────────────────────────────────────┤
   │ bd-453: Structure analysis [chapter]    │
   │    Started: 5 hours ago                   │
   │    Status: in_progress                  │
   │    Recovery count: 0                       │
   │    [Auto-mark ready] [Review] [Skip]    │
   └──────────────────────────────────────────┘
   ```
4. **User selects actions** for each task:
   - **Redispatch**: Re-invoke subagent with original context
   - **Mark Ready**: Change status to ready for manual handling
   - **Skip**: Leave as-is for now
5. **Prevent loops**: Track recovery attempts to avoid infinite redispatch

## Beads Storage Utilization

Maximize beads capabilities for full context and progress tracking:

**Description Field**: Store complete task context, requirements, success criteria, and expected outputs
**Comments**: Use structured JSON for detailed progress updates with metadata
**Type Field**: Always "task" for filtering and organization
**Status Tracking**: in_progress → completed/blocked with detailed reasons in closing messages
**Git Integration**: All changes persisted and version-controlled

## Rules for Agents

- **Always create delegation issue** before invoking subagents
- **Include full context** in issue description for recovery purposes
- **Use structured comments** for progress updates (JSON format recommended)
- **Recovery runs automatically** on session start when incomplete tasks exist
- **Manual recovery** available via `/bd-list --status in_progress --type task`

## Safety Measures

- **Recovery count tracking**: Prevents infinite redispatch loops
  - First redispatch: recovery_count = 1
  - Second: recovery_count = 2
  - Third: Mark as ready and require manual review
- **Stale task handling**: Tasks older than 1 hour require manual review before auto-redispatch
- **Failed recovery marking**: Tasks that fail to recover multiple times marked for manual attention

## Examples

### Delegation Example

```
Author: "I need to verify this claim. Loading orchestration skill..."
→ skill({ name: "orchestration" })

Author: "Creating delegation issue..."
→ /bd-create "Verify claim about event X" --type task --description "Full task context including claim details, sources to check, chapter reference, and output location: research/verification.md"

Author: "Invoking @fact-checker with issue ID..."
→ @fact-checker You have been assigned task bd-123.
Context: [full task context from beads issue]

Fact-checker: "Accepting task bd-123..."
→ /bd-update bd-123 --status in_progress

Fact-checker: [Working on verification...]
→ /bd-comment bd-123 '{"phase": "verification", "progress": "50%", "current_action": "Checking primary sources", "milestones": ["Source 1 reviewed"], "blockers": null, "output_location": "research/verification.md"}'

Fact-checker: [Cross-referencing sources...]
→ /bd-comment bd-123 '{"phase": "verification", "progress": "75%", "current_action": "Cross-referencing 3 independent sources", "milestones": ["Source 1 reviewed", "Source 2 found", "Source 3 found"], "blockers": null}'

Fact-checker: "Verification complete. Writing results..."
→ Writes to research/verification.md
→ /bd-close bd-123 --reason "Verified: All 3 sources confirm claim with high confidence. Triangulation satisfied. Results saved to research/verification.md"
```

### Recovery Example

```
[Session starts, beads plugin injects context]

Orchestration skill: "Running recovery_check()..."
→ bd list --status in_progress --type task --json
→ Finds 2 incomplete tasks

Orchestration skill: "Found 2 incomplete delegations from previous session:

┌──────────────────────────────────────────┐
│ bd-800: Verify claim event X         │
│    Started: 5 minutes ago              │
│    Status: in_progress                 │
│    Recovery count: 0                     │
│    [Redispatch] [Skip] [Mark Ready]  │
├──────────────────────────────────────────┤
│ bd-801: Edit section Y               │
│    Started: 5 minutes ago              │
│    Status: in_progress                 │
│    Recovery count: 0                     │
│    [Redispatch] [Skip] [Mark Ready]  │
└──────────────────────────────────────────┘

User: "Redispatch both"
→ For bd-800: @fact-checker You have been assigned task bd-800 (redispatch)...
→ For bd-801: @editor You have been assigned task bd-801 (redispatch)...

[Both subagents resume work with full context from beads issues]
```

## Troubleshooting

### Recovery not appearing on session start

If incomplete tasks exist but recovery doesn't trigger:
1. Check that orchestration skill is loaded: Verify skill({ name: "orchestration" }) executes successfully
2. Check beads plugin is working: Verify beads context is injected (look for `<beads-context>` in conversation)
3. Manually run recovery: Execute `bd list --status in_progress --type task --json` to find incomplete tasks

### Task not found when trying to monitor

1. Verify issue ID is correct (includes prefix: new-book-agent-xxx)
2. Check task is in your repository: Run `bd show <issue_id>`
3. Verify type is "task" if filtering by type

### Structured comment format issues

If JSON comments fail to parse:
1. Ensure JSON is valid (use online validator if needed)
2. Check for escaped quotes in bash: Use single quotes around entire JSON object
3. Test with simpler format: Plain text comments work as fallback

## Requirements

- **Beads CLI installed** (bd commands available)
- **Beads repository initialized** (bd init run)
- **opencode-beads plugin** configured and active
- **Permission for skill tool** granted to agents that use delegation
- **Permission for bash tool** granted to subagents for beads commands
