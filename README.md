# New Book Agent

Multi-agent system for writing books in the Atlantic Standard style—clinically detached yet viscerally engaged prose that stages discovery rather than presenting answers.

## Quick Start

```bash
cd /home/workstation/Workspace/new-book-agent
# Start OpenCode and use agents
```

## Architecture

```
.opencode/
├── prompts/           # Agent prompts (author, editor, researcher, etc.)
├── skills/            # OpenCode skills
│   ├── orchestration/ # Task delegation and beads tracking
│   └── language-detector/ # Auto-detect English/German and load rules
└── opencode.json      # Agent configuration
```

## Agents

| Agent | Role |
|-------|------|
| @author | Write content following Atlantic Standard |
| @editor | Grammar, style, clarity review |
| @researcher | Find sources, gather data |
| @fact-checker | Verify claims with triangulation |
| @structure-analyst | Chapter flow and pressure buildup |
| @style-guide | Voice consistency, metaphor types |
| @citation-manager | Bibliography and citations |
| @outline-developer | Chapter/section outlines |

## Skills

### Orchestration (`skill({ name: "orchestration" })`)

Task delegation with beads issue tracking:

```bash
bd create "Task title" --type task --priority 2
bd update <id> --status in_progress
bd close <id> --reason "Completed"
```

### Language Detector (`skill({ name: "language-detector" })`)

Auto-detects language from filename (`*_de.md` = German, `*_en.md` = English) and loads:

- **German**: `atlantic-standard-de.txt` + `german-grammar.txt`
- **English**: `atlantic-standard-en.txt` + `english-grammar.txt`

## Directory Structure

```
.
├── .beads/           # Beads task tracking (SQLite)
├── .opencode/        # OpenCode configuration
├── analysis/         # Generated reports
├── chapters/         # Book chapters
├── images/           # Figures and images
├── outlines/         # Chapter outlines
├── references/       # Bibliography
└── research/         # Research materials
```

## Beads Commands

```bash
bd ready              # Show available tasks
bd list --status open # All open issues
bd show <id>          # Issue details
bd update <id> --status in_progress
bd close <id> --reason "explanation"
```

## Atlantic Standard Voice

**Clinically Detached:** Analyze with the precision of an engineer explaining why a bridge collapsed.

**Viscerally Engaged:** Use words that bleed, weigh, and burn (ice, iron, incinerate, flesh, machine gun).

**Mandate:** Write like an engineer describing a fire. Precise mechanics; searing heat.

## Key Rules

- Every paragraph ends by invalidating, reframing, or removing alternatives
- Every claim has exact dates, amounts, names, or document titles
- Major claims use triangulation (1 primary + 2 secondary sources)
- No AI ticks ("In conclusion," "It is important to note")
- No soft metaphors (textiles/botany)—use physics/mechanics/architecture/war
- No meta-narrative (self-insertion)

## Writing in German

Filename: `*_de.md`

German-specific rules:
- V2 word order (verb second in main clauses)
- Strategic nominalstil for weight
- Schachtelsätze (nested clauses) acceptable
- Revers: aber, doch, jedoch, dennoch
- Genitiv-attribute for precision

## Writing in English

Filename: `*_en.md`

English-specific rules:
- SVO word order
- Active verbs over nominalizations
- Varied sentence lengths for rhythm
- Reversals: but, yet, instead
- Parallel structure in lists

## Building the Book

The `build_book.py` script aggregates all chapters, consolidates footnotes with contiguous numbering, and generates the final manuscript.

### Commands

**Basic Build (Markdown only):**
```bash
python build_book.py
```

**Build with DOCX Export:**
```bash
python build_book.py --docx
```

**Build for specific language (default is 'de'):**
```bash
python build_book.py --lang en --docx
```

**Other Flags:**
- `--draft`: Adds draft markers to the output.
- `--watch`: Watches chapters for changes and rebuilds automatically.
- `--stats`: Shows chapter and footnote statistics.

### Output
All generated files are placed in the `dist/` directory:
- `dist/book.md`: Consolidated Markdown manuscript.
- `dist/book.docx`: Formatted Word document (if `--docx` is used).

### Formatting
The DOCX export uses `tools/template_5x8.docx` as a reference. The build script automatically maps your Word styles to the generated content, ensuring font, indentation, and margin consistency.

## Directory Structure

```
.
├── dist/             # Compiled book files (book.md, book.docx)
├── chapters/         # Source chapter files (chapter_*.md)
├── tools/            # Build scripts and DOCX templates
├── .beads/           # Beads task tracking (SQLite)
├── .opencode/        # OpenCode configuration
├── analysis/         # Generated reports
├── images/           # Figures and images
├── outlines/         # Chapter outlines
├── references/       # Bibliography
└── research/         # Research materials
```
