#!/usr/bin/env python3
"""
tools/footnote_manager.py

Consolidates footnote definitions, renumbers references sequentially across chapters,
detects orphans and duplicates, and writes diagnostics. Supports --dry-run and --apply.

Usage examples:
  python tools/footnote_manager.py --dry-run
  python tools/footnote_manager.py --apply --allow-orphans
"""

import re
import os
import sys
import argparse
import json
from collections import OrderedDict, defaultdict
from datetime import datetime, timezone


# allow labels with letters, digits, underscores and hyphens (e.g. UMA_Kosten, Redispatch)
DEF_LINE_RE = re.compile(r'^\[\^([A-Za-z0-9_-]+)\]:\s*(.*)$')
REF_RE = re.compile(r'\[\^([A-Za-z0-9_-]+)\]')


def find_chapter_files(chapters_dir='chapters'):
    files = sorted([os.path.join(chapters_dir, f)
                    for f in os.listdir(chapters_dir)
                    if f.startswith('chapter_') and f.endswith('.md')])
    return files


def parse_all_definitions(text, source_name):
    """Return list of (name, definition_text) tuples, preserving order and duplicates."""
    defs = []
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        m = DEF_LINE_RE.match(lines[i])
        if m:
            name = m.group(1)
            rest = m.group(2)
            block_lines = [rest]
            i += 1
            # capture following indented lines or continuation lines
            while i < len(lines) and not DEF_LINE_RE.match(lines[i]):
                block_lines.append(lines[i])
                i += 1
            def_text = '\n'.join(block_lines).rstrip()
            defs.append((name, def_text, source_name))
        else:
            i += 1
    return defs


def parse_definitions_unique(text):
    """Return OrderedDict{name -> text} keeping first occurrence only."""
    defs = OrderedDict()
    for name, text, _ in parse_all_definitions(text, None):
        if name not in defs:
            defs[name] = text
    return defs


def extract_text_without_definitions(text):
    lines = text.splitlines()
    out_lines = []
    i = 0
    while i < len(lines):
        if DEF_LINE_RE.match(lines[i]):
            # skip this definition block
            i += 1
            while i < len(lines) and not DEF_LINE_RE.match(lines[i]) and lines[i].strip() != '':
                i += 1
            while i < len(lines) and lines[i].strip() == '':
                i += 1
            continue
        out_lines.append(lines[i])
        i += 1
    return '\n'.join(out_lines)


def scan_repository(chapter_files, global_footnotes_path):
    # Gather definitions and references from chapters
    chapter_defs = {}
    chapter_refs = {}
    for path in chapter_files:
        text = open(path, 'r', encoding='utf-8').read()
        defs = parse_definitions_unique(text)
        text_only = extract_text_without_definitions(text)
        refs = REF_RE.findall(text_only)
        chapter_defs[path] = defs
        chapter_refs[path] = refs

    # Parse global footnotes - keep all definitions with their order
    global_defs_list = []
    if os.path.exists(global_footnotes_path):
        global_text = open(global_footnotes_path, 'r', encoding='utf-8').read()
        global_defs_list = parse_all_definitions(global_text, global_footnotes_path)

    return chapter_defs, chapter_refs, global_defs_list


def build_mapping(chapter_files, chapter_defs, chapter_refs, global_defs_list, global_footnotes_path='chapters/footnotes.md', start=1):
    """Build mapping from old labels to new sequential numbers.
    
    Strategy:
    1. Process chapters in order
    2. For each chapter, first assign numbers to local definitions in order of appearance
    3. Then for each reference in the chapter that needs a global definition, 
       assign the next global definition with a matching label
    4. This ensures that multiple [^4] definitions get different numbers based on usage order
    """
    # Track which global definitions have been assigned
    global_def_index = 0
    
    # Build lookup: label -> list of (index, definition_text) for global defs
    global_defs_by_label = defaultdict(list)
    for idx, (name, text, source) in enumerate(global_defs_list):
        global_defs_by_label[name].append((idx, text))
    
    # Track which global defs have been used
    used_global_indices = set()
    
    # Result structures
    label_to_number = {}  # Maps (chapter, label) or label to number - for simple cases
    definitions_by_number = OrderedDict()  # number -> {name, text, source, chapter}
    current_number = start
    
    # First pass: process chapter-local definitions
    for path in chapter_files:
        chapter_name = os.path.basename(path)
        defs = chapter_defs.get(path, {})
        
        for name, def_text in defs.items():
            definitions_by_number[current_number] = {
                'name': name,
                'text': def_text,
                'source': path,
                'chapter': chapter_name
            }
            label_to_number[(path, name)] = current_number
            label_to_number[name] = current_number  # Also store simple mapping
            current_number += 1
    
    # Second pass: process references and assign global definitions in order
    for path in chapter_files:
        chapter_name = os.path.basename(path)
        refs = chapter_refs.get(path, [])
        
        for ref in refs:
            # Check if we already have a mapping for this reference in this chapter context
            if (path, ref) in label_to_number:
                continue
            if ref in label_to_number and ref not in [d['name'] for d in definitions_by_number.values() if d.get('chapter') == chapter_name]:
                # Use existing mapping if not chapter-specific
                label_to_number[(path, ref)] = label_to_number[ref]
                continue
            
            # Need to assign a global definition
            if ref in global_defs_by_label:
                # Find the next unused global definition with this label
                assigned = False
                for idx, def_text in global_defs_by_label[ref]:
                    if idx not in used_global_indices:
                        definitions_by_number[current_number] = {
                            'name': ref,
                            'text': def_text,
                            'source': global_footnotes_path,
                            'global_index': idx
                        }
                        label_to_number[(path, ref)] = current_number
                        used_global_indices.add(idx)
                        current_number += 1
                        assigned = True
                        break
                
                if not assigned:
                    # All global defs for this label used - create a placeholder
                    label_to_number[(path, ref)] = None
            else:
                # No definition found
                label_to_number[(path, ref)] = None
    
    # Third pass: add any remaining unused global definitions
    for idx, (name, text, source) in enumerate(global_defs_list):
        if idx not in used_global_indices:
            definitions_by_number[current_number] = {
                'name': name,
                'text': text,
                'source': global_footnotes_path,
                'global_index': idx,
                'orphan': True
            }
            current_number += 1
    
    # Build simple mapping for output
    simple_mapping = OrderedDict()
    for path in chapter_files:
        refs = chapter_refs.get(path, [])
        defs = chapter_defs.get(path, {})
        
        # Add mappings for definitions
        for name in defs.keys():
            if (path, name) in label_to_number and label_to_number[(path, name)]:
                simple_mapping[name] = label_to_number[(path, name)]
        
        # Add mappings for references
        for ref in refs:
            if (path, ref) in label_to_number and label_to_number[(path, ref)]:
                if ref not in simple_mapping:
                    simple_mapping[ref] = label_to_number[(path, ref)]
    
    return simple_mapping, definitions_by_number, current_number, label_to_number


def generate_reports(mapping, definitions_by_number, chapter_defs, chapter_refs, chapter_files, out_dir='reports', global_footnotes_path='chapters/footnotes.md'):
    os.makedirs(out_dir, exist_ok=True)
    # JSON report
    report = {
        'mapping': mapping,
        'definitions': definitions_by_number,
        'chapters': {}
    }
    for path in chapter_files:
        report['chapters'][path] = {
            'definitions': list(chapter_defs.get(path, {}).keys()),
            'references': chapter_refs.get(path, [])
        }

    with open(os.path.join(out_dir, 'footnote_report.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    # Human-readable report
    lines = []
    lines.append('# Footnote report')
    lines.append(f'Generated: {datetime.now(timezone.utc).isoformat()}Z')
    lines.append(f'\nTotal footnotes: {len(definitions_by_number)}')
    
    lines.append('\n## Mapping (old label -> new number)')
    # Sort by value (new number) for readability
    for k, v in sorted(mapping.items(), key=lambda x: x[1]):
        lines.append(f'- [{k}] -> [^{v}]')

    lines.append('\n## Definitions (by new number)')
    for num in sorted(definitions_by_number.keys()):
        info = definitions_by_number[num]
        text = info['text'] if info['text'] is not None else '[MISSING]'
        source = info.get('source', 'unknown')
        orphan_mark = ' [ORPHAN]' if info.get('orphan') else ''
        lines.append(f'- [^{num}]{orphan_mark} ({info["name"]}) from {source}: {text[:150].replace(chr(10)," ")}{"..." if len(str(text))>150 else ""}')

    # Detect orphans
    referenced = set()
    for refs in chapter_refs.values():
        referenced.update(refs)

    defined = set()
    for defs in chapter_defs.values():
        defined.update(defs.keys())
    defined.update([definitions_by_number[num]['name'] for num in definitions_by_number])

    orphan_refs = sorted(list(referenced - defined))
    orphan_defs = sorted(list(defined - referenced))

    lines.append('\n## Orphan references (referenced in text but no definition found)')
    if orphan_refs:
        for r in orphan_refs:
            lines.append(f'- {r}')
    else:
        lines.append('- None')

    lines.append('\n## Orphan definitions (defined but never referenced)')
    if orphan_defs:
        for d in orphan_defs:
            lines.append(f'- {d}')
    else:
        lines.append('- None')

    with open(os.path.join(out_dir, 'footnote_report.md'), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines))

    return orphan_refs, orphan_defs


def apply_changes(mapping, definitions_by_number, chapter_files, chapter_defs, chapter_refs, start=1, backup=True):
    # backup
    ts = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
    backup_dir = f'backups_footnotes_{ts}'
    if backup:
        os.makedirs(backup_dir, exist_ok=True)
        for path in chapter_files + ['chapters/footnotes.md']:
            if os.path.exists(path):
                with open(path, 'r', encoding='utf-8') as f:
                    data = f.read()
                open(os.path.join(backup_dir, os.path.basename(path)), 'w', encoding='utf-8').write(data)

    # Update chapters: replace references and remove local definitions
    for path in chapter_files:
        text = open(path, 'r', encoding='utf-8').read()
        # replace refs
        def replace_ref(m):
            name = m.group(1)
            if name in mapping:
                return f'[^{mapping[name]}]'
            return m.group(0)

        text = REF_RE.sub(replace_ref, text)

        # remove local definition blocks
        lines = text.splitlines()
        out = []
        i = 0
        while i < len(lines):
            if DEF_LINE_RE.match(lines[i]):
                # skip until next blank line
                i += 1
                while i < len(lines) and lines[i].strip() != '' and not DEF_LINE_RE.match(lines[i]):
                    i += 1
                while i < len(lines) and lines[i].strip() == '':
                    i += 1
                continue
            out.append(lines[i])
            i += 1

        cleaned = '\n'.join(out).rstrip() + '\n'
        with open(path, 'w', encoding='utf-8') as f:
            f.write(cleaned)

    # Write consolidated footnotes.md
    footpath = os.path.join('chapters', 'footnotes.md')
    entries = []
    for num in sorted(definitions_by_number.keys()):
        info = definitions_by_number[num]
        text = info['text'] or ''
        entries.append(f'[^{num}]: {text}')

    with open(footpath, 'w', encoding='utf-8') as f:
        f.write('\n'.join(entries) + '\n')

    return backup_dir


def main(argv=None):
    parser = argparse.ArgumentParser(description='Consolidate and renumber footnotes across book chapters')
    parser.add_argument('--dry-run', action='store_true', help='Analyze without making changes')
    parser.add_argument('--apply', action='store_true', help='Apply the consolidation')
    parser.add_argument('--start', type=int, default=1, help='Starting footnote number (default: 1)')
    parser.add_argument('--chapters-dir', default='chapters', help='Directory containing chapter files')
    parser.add_argument('--footnotes-file', default=os.path.join('chapters', 'footnotes.md'), help='Path to footnotes file')
    parser.add_argument('--allow-orphans', action='store_true', help='Apply changes even if orphan definitions exist')
    args = parser.parse_args(argv)

    chapter_files = find_chapter_files(args.chapters_dir)
    chapter_defs, chapter_refs, global_defs_list = scan_repository(chapter_files, args.footnotes_file)
    mapping, definitions_by_number, next_num, label_to_number = build_mapping(
        chapter_files, chapter_defs, chapter_refs, global_defs_list, 
        global_footnotes_path=args.footnotes_file, start=args.start
    )
    orphan_refs, orphan_defs = generate_reports(
        mapping, definitions_by_number, chapter_defs, chapter_refs, chapter_files, 
        out_dir='reports', global_footnotes_path=args.footnotes_file
    )

    summary = {
        'chapters': len(chapter_files),
        'total_footnotes': len(definitions_by_number),
        'orphan_refs': len(orphan_refs),
        'orphan_defs': len(orphan_defs)
    }

    print('Summary:')
    print(json.dumps(summary, indent=2))

    if args.apply:
        if orphan_refs:
            print('ERROR: Orphan references detected (referenced but not defined). Resolve them before applying.')
            sys.exit(2)
        if orphan_defs and not args.allow_orphans:
            print(f'WARNING: {len(orphan_defs)} orphan definitions detected (defined but never referenced).')
            print('Use --allow-orphans to proceed anyway, or clean up unused definitions.')
            sys.exit(2)
        backup_dir = apply_changes(mapping, definitions_by_number, chapter_files, chapter_defs, chapter_refs, start=args.start)
        print(f'Applied changes; backup created at {backup_dir}')
    else:
        print('Dry run complete. Reports written to reports/footnote_report.*')


if __name__ == '__main__':
    main()
