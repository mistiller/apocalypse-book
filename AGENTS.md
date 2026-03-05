# AGENTS.md

This file provides guidelines for agentic coding agents operating in this repository.

## Build / Lint / Test Commands

This is an OpenCode-based multi-agent writing system with a book build pipeline.

### OpenCode Commands

```bash
# Start OpenCode
opencode
```

### Book Build Pipeline

```bash
# Build complete book from chapters/
python3 build_book.py

# Build with draft markers
python3 build_book.py --draft

# Show chapter/footnote statistics
python3 build_book.py --stats

# Watch for changes and rebuild automatically
python3 build_book.py --watch

# Output: book.md (consolidated chapters with sequential footnotes)
```

### Beads Workflow Commands

```bash
# Task management (primary workflow)
bd ready              # Show available tasks
bd list --status open # List all open issues
bd show <id>          # Issue details
bd update <id> --status in_progress
bd close <id> --reason "explanation"

# Create task with priority (0=critical, 4=backlog)
bd create "Task title" --type task --priority 2
```

### No Test Suite

This repository contains markdown, prompts, and configuration—no executable tests.

## Code Style Guidelines

### File Types

| Extension | Type | Formatting |
|-----------|------|------------|
| `.md` | Markdown | 2 spaces indent, 80-char wrapping, proper heading hierarchy |
| `.txt` | Agent prompts | Plain text, no comments |
| `.json` | Config | Standard JSON, 2-space indent |
| `.yaml` | Config | 2-space indent, no tabs |

### Markdown Conventions

- Use `#` for top-level, `##` for sections, `###` for subsections
- Two blank lines between paragraphs
- Inline code with backticks: `` `code` ``
- Code blocks with language tag: ````markdown` for markdown
- Lists: `-` for bullets, `1.` for ordered, 2-space indent
- Links: `[text](url)` inline, no reference-style links

### Prompt File Conventions (`.opencode/prompts/*.txt`)

- Plain text files, no markdown formatting
- Sections separated by `##` headers
- Constraints in all-caps: `**NEVER**`, `**MUST**`
- Examples in code blocks: `> Good: ...`
- Self-check lists with `✓` checkmarks
- No comments—write directly

### OpenCode Config (`.opencode/opencode.json`)

- Schema: `https://opencode.ai/config.json`
- Agent prompts: `"{file:./prompts/<filename>.txt}"`
- Tools: boolean flags (`true`/`false`)
- Temperature: 0.1-0.7 (lower = more precise)

### Skill Files (`.opencode/skills/*/SKILL.md`)

- YAML frontmatter required:
  ```yaml
  ---
  name: skill-name
  description: One-line description
  license: MIT
  compatibility: opencode
  metadata:
    version: "1.0.0"
    triggers: []
    auto_load: false
  ---
  ```
- Markdown body after frontmatter
- Sections: `## What I Do`, `## Usage`, `## Examples`

### Beads Comments

Use structured JSON for progress tracking:
```json
{
  "phase": "research|verification|writing|editing",
  "progress": "percentage",
  "current_action": "specific task",
  "milestones": ["item1", "item2"],
  "blockers": "issue or null"
}
```

### Naming Conventions

| Item | Convention | Example |
|------|------------|---------|
| Prompts | kebab-case | `fact-checker.txt` |
| Skills | kebab-case | `language-detector` |
| Chapters | `chapter-N[-lang].md` | `chapter-9_de.md` |
| Beads issues | auto-prefixed | `new-book-agent-123` |
| Skills (frontmatter) | kebab-case | `name: orchestration` |

### Directory Structure

```
.opencode/
├── prompts/           # Agent prompts (*.txt)
├── skills/            # Skills with SKILL.md
│   └── {skill}/
│       └── SKILL.md
├── opencode.json      # Agent config
└── package.json       # Dependencies

.beads/                # Beads task tracking
├── beads.db           # SQLite database
├── config.yaml        # Beads config
└── issues.jsonl       # Issue log

chapters/              # Book content (*.md)
analysis/              # Generated reports (*.md)
research/              # Research materials (*.md)
```

### No Import / Export Rules

This repository uses markdown and plain text—no code imports.

### Error Handling

- Agent prompts: Use `**NEVER**` constraints for critical rules
- Beads: Always provide `--reason` when closing issues
- Beads blocking: Document blockers in structured comments

### General Guidelines

- Preserve existing file structure and naming
- Follow language-specific conventions (English vs German)
- Use skills framework (`skill({ name: "..." })`) for reusable logic
- Never modify node_modules or .git directories
- Beads workflow preferred over ad-hoc todo lists for multi-session work
