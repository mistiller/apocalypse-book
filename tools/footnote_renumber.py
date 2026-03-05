#!/usr/bin/env python3
"""
Renumber footnotes sequentially across chapters.
Algorithm: For each footnote number N in the chapter, replace ALL [^N] refs 
AND [^N]: defs TOGETHER before processing the next number.
"""

import re
import os
import argparse


REF_RE = re.compile(r'\[\^([0-9]+)\]')
DEF_RE = re.compile(r'\[\^([0-9]+)\]:')


def find_footnote_order(text):
    """Find all footnote numbers in order of first appearance (refs or defs)."""
    numbers = []
    seen = set()
    for m in REF_RE.finditer(text):
        num = m.group(1)
        if num not in seen:
            numbers.append(num)
            seen.add(num)
    for m in DEF_RE.finditer(text):
        num = m.group(1)
        if num not in seen:
            numbers.append(num)
            seen.add(num)
    return numbers


def renumber_chapter(text, offset):
    """Renumber all footnotes in a chapter, processing each number holistically."""
    # Get all footnote numbers in order
    footnote_numbers = find_footnote_order(text)
    
    # For each footnote number, replace BOTH refs AND defs together
    for i, old_num in enumerate(footnote_numbers):
        new_num = i + 1 + offset
        
        # Replace all references [^N]
        old_ref = f'[^{old_num}]'
        new_ref = f'[^{new_num}]'
        text = text.replace(old_ref, new_ref)
        
        # Replace definition [^N]:
        old_def = f'[^{old_num}]:'
        new_def = f'[^{new_num}]:'
        text = text.replace(old_def, new_def)
    
    return text


def get_footnote_count(text):
    """Count unique footnote references."""
    numbers = find_footnote_order(text)
    return len(numbers)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--apply', action='store_true')
    parser.add_argument('--chapters-dir', default='chapters')
    args = parser.parse_args()
    
    # Get chapter files
    files = sorted([f for f in os.listdir(args.chapters_dir) 
                   if f.startswith('chapter_') and f.endswith('.md')])
    
    print(f"Found {len(files)} chapters")
    
    running_offset = 0
    
    for f in files:
        path = os.path.join(args.chapters_dir, f)
        with open(path, 'r') as fp:
            text = fp.read()
        
        count = get_footnote_count(text)
        
        if count > 0:
            new_text = renumber_chapter(text, running_offset)
            new_range = f"{running_offset + 1} - {running_offset + count}"
            running_offset += count
        else:
            new_text = text
            new_range = "none"
        
        if args.dry_run:
            print(f"[DRY] {f}: {count} footnotes, new_range={new_range}")
        elif args.apply:
            with open(path, 'w') as fp:
                fp.write(new_text)
            print(f"[APPLIED] {f}: {count} footnotes, new_range={new_range}")
    
    # Verify
    if args.apply:
        print("\n=== VERIFICATION ===")
        for f in files:
            path = os.path.join(args.chapters_dir, f)
            with open(path, 'r') as fp:
                text = fp.read()
            refs = set(int(m.group(1)) for m in REF_RE.finditer(text))
            defs = set(int(m.group(1)) for m in DEF_RE.finditer(text))
            if refs == defs:
                print(f"OK: {f}")
            else:
                print(f"FAIL: {f} - refs only: {refs - defs}")


if __name__ == '__main__':
    main()
