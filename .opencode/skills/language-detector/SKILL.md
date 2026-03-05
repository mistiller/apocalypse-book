---
name: language-detector
description: Automatically detect text language and load appropriate Atlantic Standard style guides and grammar rules
license: MIT
compatibility: opencode
metadata:
  version: "1.0.0"
  triggers:
    - on_task_start
  auto_load: true
---

## What I Do

- Detect the language of text being written or edited
- Automatically load the appropriate Atlantic Standard style guide
- Load language-specific grammar rules (English or German)
- Apply correct writing conventions throughout the task

## Language Detection

At the start of EVERY writing/editing task, detect the language:

### Detection Methods (in priority order)

1. **File Extension** (most reliable):
   - `*_de.md` → German
   - `*_en.md` → English
   - Default to English if unclear

2. **Content Sampling** (if no clear extension):
   - Check for German articles: `der`, `die`, `das`, `ein`, `eine`
   - Check for German characters: `ä`, `ö`, `ü`, `ß`
   - Check for German function words: `und`, `der`, `die`, `in`, `zu`, `nicht`, `von`
   - Count German vs English indicators
   - If > 40% indicators are German → German

### Decision Rule

```
IF filename contains "_de" OR German indicators > 40%:
    Language = German
ELSE:
    Language = English
```

## Skill Loading

Once language is detected, load the appropriate skills:

### For German
- `.opencode/skills/atlantic-standard-de.txt`
- `.opencode/skills/german-grammar.txt`

### For English
- `.opencode/skills/atlantic-standard-en.txt`
- `.opencode/skills/english-grammar.txt`

## Usage

### Author Agent

```
At task start:
1. Detect language from filename/content
2. Load appropriate skills
3. Apply rules throughout writing

Example output:
Language detected: German
Skills loaded:
  - atlantic-standard-de.txt
  - german-grammar.txt
Applying: V2 word order, strategic nominalstil, German revers patterns
```

### Editor Agent

```
At task start:
1. Detect language from filename/content
2. Load appropriate grammar rules
3. Apply language-specific editing rules

Example output:
Language detected: German
Skills loaded:
  - atlantic-standard-de.txt
  - german-grammar.txt
Editing with: V2 word order, strategic nominalstil, German revers patterns
```

### Style-guide Agent

```
At task start:
1. Detect language from filename/content
2. Load appropriate style guide
3. Apply language-specific style rules
```

## Key Differences Summary

| Aspect | English | German |
|--------|---------|--------|
| Word order | SVO (Subject-Verb-Object) | V2 (Verb Second), verb-final in clauses |
| Nominalstil | Avoid (use verbs) | Strategic (use for weight) |
| Passiv | Avoid (prefer active) | Acceptable (strategic use) |
| Metaphors | Physics/Mechanics/Architecture/War | Same + German-specific |
| Reversals | but, yet, instead | aber, doch, jedoch, dennoch |
| Sentence length | Varies | Longer acceptable (Schachtelsätze) |
| Genitive | Avoid (prefer of) | Use (analytical precision) |

## Integration Points

This skill integrates with:
- **Author agent**: Auto-loads at task start, applies language-specific rules
- **Editor agent**: Auto-loads at task start, applies grammar rules
- **Style-guide agent**: Auto-loads at task start, applies style rules
- **Orchestration skill**: Works alongside delegation and recovery

## Self-Check

Before completing any writing/editing task, verify:

- Language was detected at task start
- Appropriate skills were loaded
- Language-specific rules were applied throughout
- Output follows the correct language conventions
