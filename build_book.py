#!/usr/bin/env python3
"""
Book Build Script
=================
Collates chapter markdown files and consolidates footnotes into a continuous,
sequential, unique numbering system.

Usage:
    python build_book.py           # Build book from chapters/
    python build_book.py --draft   # Build with draft markers
    python build_book.py --watch   # Watch for changes and rebuild
    python build_book.py --stats   # Show chapter/footnote statistics
"""

import re
import sys
import subprocess
import argparse
from pathlib import Path
from collections import OrderedDict
from typing import Dict, List, Tuple, Optional


import uuid

class FootnoteProcessor:
    """Processes and consolidates footnotes across chapters using safe UUID replacements."""

    def __init__(self):
        self.footnote_map: Dict[str, Tuple[str, int]] = {}  # old_ref -> (content, new_number)
        self.chapter_footnotes: Dict[str, Dict[str, str]] = {}  # chapter -> {old_ref: content}
        self.used_numbers: OrderedDict = OrderedDict()  # number -> (original_ref, content)

    def extract_footnotes(self, content: str) -> Dict[str, str]:
        """Extract all footnotes from a chapter content.
        
        Only matches footnote definitions at the start of a line (typically in ## Quellen section),
        not inline footnote references like text.[^1] More text.
        """
        pattern = r'^\[\^([^\]]+)\]:?\s*(.+?)(?=\n\[\^|\n## |\Z)'
        footnotes = {}
        for match in re.finditer(pattern, content, re.MULTILINE | re.DOTALL):
            ref = match.group(1)
            note = match.group(2).strip()
            # Only capture if it looks like a citation (starts with quote, author, or is short)
            # and not if it contains paragraph breaks or looks like body text
            if note and len(note) < 500 and not re.search(r'\n\n|\n[A-Z][a-z]+\s+[^\[]', note):
                footnotes[ref] = note
        return footnotes

    def normalize_chapter_order(self, chapters: List[Path]) -> List[Path]:
        """Sort chapters by filename, handling chapter-N and chapter-N_lang patterns."""
        def chapter_sort_key(path: Path) -> Tuple[int, str]:
            name = path.stem
            match = re.match(r'chapter(?:s)?_?(\d+)(?:_([a-z]{2}))?', name)
            if match:
                num = int(match.group(1))
                lang = match.group(2) or ''
                return (num, lang)
            return (9999, name)
        return sorted(chapters, key=chapter_sort_key)

    def process_chapters(self, chapter_files: List[Path]) -> Tuple[str, List[str]]:
        """Process all chapters and return consolidated content with new footnote references."""
        self.footnote_map = {}
        self.chapter_footnotes = {}
        self.used_numbers = OrderedDict()

        global_counter = 1
        content_parts = []
        all_footnotes = {}

        for chapter_path in self.normalize_chapter_order(chapter_files):
            chapter_content = chapter_path.read_text(encoding='utf-8')

            # Remove YAML frontmatter if present
            if chapter_content.startswith('---'):
                match = re.match(r'^---.*?---\n', chapter_content, re.DOTALL)
                if match:
                    chapter_content = chapter_content[match.end():]

            # Extract chapter title
            title_match = re.match(r'^#\s+(.+)$', chapter_content, re.MULTILINE)
            chapter_title = title_match.group(1) if title_match else chapter_path.stem

            chapter_footnotes = self.extract_footnotes(chapter_content)
            self.chapter_footnotes[chapter_path.stem] = chapter_footnotes

            # Strip out the dangling '## Quellen' or '## Sources' section
            # and remove all footnote definitions from the end of the chapter content
            # so they don't appear in the middle of the final book.
            chapter_content = re.sub(r'\n+##*\s*(Quellen|Sources)\s*\n+.*$', '\n', chapter_content, flags=re.DOTALL | re.IGNORECASE)
            
            # Additional cleanup in case the definitions existed without a strict header
            chapter_content = re.sub(r'\n+\[\^[^\]]+\]:.*$', '\n', chapter_content, flags=re.MULTILINE | re.DOTALL)

            # Assign new sequential numbers to this chapter's distinct footnotes
            # Discover inline references in exact order of appearance
            ref_pattern = re.compile(r'\[\^([^\]]+)\](?!\:)')
            references_in_text = [m.group(1) for m in ref_pattern.finditer(chapter_content)]
            
            old_to_new = {}
            for old_id in references_in_text:
                if old_id not in old_to_new:
                    # We map old_id -> new global counter number
                    new_num_str = str(global_counter)
                    old_to_new[old_id] = new_num_str
                    
                    # Store original note content
                    note_content = chapter_footnotes.get(old_id, f"MISSING DEFINITION FOR {old_id}")
                    self.used_numbers[global_counter] = (old_id, note_content)
                    global_counter += 1

            # Some definitions might not have references in the text. Map them to the end.
            for old_id in chapter_footnotes.keys():
                if old_id not in old_to_new:
                    new_num_str = str(global_counter)
                    old_to_new[old_id] = new_num_str
                    
                    self.used_numbers[global_counter] = (old_id, chapter_footnotes[old_id])
                    global_counter += 1

            # SAFE TWO-PASS REPLACEMENT (via UUID)
            old_to_uuid = {old_id: uuid.uuid4().hex for old_id in old_to_new.keys()}

            def phase1_ref_replacer(match):
                o_id = match.group(1)
                t_id = old_to_uuid.get(o_id, o_id)
                return f"[^{t_id}]"

            # Execute Phase 1 (Only references, definitions are stripped out of bottom anyway)
            processed_content = ref_pattern.sub(phase1_ref_replacer, chapter_content)

            uuid_to_new = {v: old_to_new[k] for k, v in old_to_uuid.items()}

            def phase2_ref_replacer(match):
                t_id = match.group(1)
                f_id = uuid_to_new.get(t_id, t_id)
                return f"[^{f_id}]"

            # Execute Phase 2
            processed_content = ref_pattern.sub(phase2_ref_replacer, processed_content)

            # Detect PLATZHALTER warnings
            for note_str in chapter_footnotes.values():
                if "PLATZHALTER" in note_str.upper():
                    print(f"\n[!] WARNING: Unresolved PLATZHALTER footnote detected in {chapter_path.name}")

            content_parts.append(processed_content)

        consolidated_footnotes = []
        for num in sorted(self.used_numbers.keys()):
            old_ref, note = self.used_numbers[num]
            consolidated_footnotes.append(f'[^{num}]: {note}')

        return '\n\n'.join(content_parts), consolidated_footnotes


class BookBuilder:
    """Builds the complete book from chapter files."""

    def __init__(self, chapters_dir: Path, output_file: Path):
        self.chapters_dir = chapters_dir
        self.output_file = output_file
        self.processor = FootnoteProcessor()

    def find_chapters(self) -> List[Path]:
        """Find all chapter markdown files."""
        if not self.chapters_dir.exists():
            return []
        # Match chapter_*.md or example_chapter_*.md patterns
        chapters = list(self.chapters_dir.glob('chapter_*.md'))
        chapters.extend(self.chapters_dir.glob('example_chapter_*.md'))
        return chapters

    def build(self, draft: bool = False, lang: str = 'de') -> bool:
        """Build the complete book."""
        chapters = self.find_chapters()

        if not chapters:
            print("No chapter files found in chapters/")
            return False

        print(f"Found {len(chapters)} chapters:")
        for ch in sorted(chapters):
            print(f"  - {ch.name}")

        content, footnotes = self.processor.process_chapters(chapters)

        lines = []

        if draft:
            lines.append('<!-- DRAFT -->\n\n')

        lines.append('# Book Title\n\n')
        lines.append('<!-- This book was automatically generated -->\n\n')

        # === FRONTMATTER ===
        if lang == 'en':
            lines.append('## Table of Contents\n\n')
        else:
            lines.append('## Inhaltsverzeichnis\n\n')
            
        sorted_chapters = self.processor.normalize_chapter_order(chapters)
        for i, ch in enumerate(sorted_chapters, 1):
            title = ch.stem.replace('_', ' ').replace('-', ' ')
            lines.append(f'{i}. [{title}](#{ch.stem})\n')

        lines.append('\n---\n\n')
        lines.append(content)
        # === BACKMATTER ===
        lines.append('\n\n---\n\n')
        
        # 1. Acknowledgements
        if lang == 'en':
            lines.append('# Acknowledgements\n\n')
            lines.append('<!-- TODO: Insert Acknowledgements here -->\n\n')
        else:
            lines.append('# Danksagung\n\n')
            lines.append('<!-- TODO: Insert Danksagung here -->\n\n')

        # 2. Footnotes
        lines.append('\n\n---\n\n')
        if lang == 'en':
            lines.append('# Footnotes\n\n')
        else:
            lines.append('# Fußnoten\n\n')
        for footnote in footnotes:
            lines.append(f'{footnote}\n')

        # Generate Bibliography
        lines.append('\n\n---\n\n')
        if lang == 'en':
            lines.append('# Bibliography\n\n')
        else:
            lines.append('# Bibliographie\n\n')
            
        bibliography_entries = set()
        for num in sorted(self.processor.used_numbers.keys()):
            _, note = self.processor.used_numbers[num]
            # Strip standard commentary references
            if not note.startswith("Eigene Analyse") and not note.startswith("Own analysis"):
                bibliography_entries.add(note)
                
        for entry in sorted(bibliography_entries, key=lambda x: x.lower()):
            lines.append(f'- {entry}\n')

        self.output_file.write_text(''.join(lines), encoding='utf-8')

        print(f"\nBuilt: {self.output_file}")
        print(f"Footnotes consolidated: {len(footnotes)}")

        return True

    def convert_to_docx(self, reference_doc: Path) -> bool:
        """Convert the built markdown book to DOCX using Pandoc."""
        if not self.output_file.exists():
            print("Error: book.md does not exist. Build it first.")
            return False

        docx_output = self.output_file.with_suffix('.docx')
        
        # Ensure Pandoc reading blocks inherit the user's manual "Normal" style
        # This keeps the user's GUI modifications intact over time
        try:
            import docx
            from docx.enum.style import WD_STYLE_TYPE
            
            if reference_doc.exists():
                doc = docx.Document(reference_doc)
                styles = doc.styles
                if 'Normal' in styles:
                    normal_style = styles['Normal']
                    for req in ['Body Text', 'Compact']:
                        if req not in styles:
                            new_style = styles.add_style(req, WD_STYLE_TYPE.PARAGRAPH)
                            new_style.base_style = normal_style
                        else:
                            styles[req].base_style = normal_style
                    
                    # Force First Paragraph to look exactly like Body Text
                    body_style = styles['Body Text']
                    if 'First Paragraph' not in styles:
                        first_param_style = styles.add_style('First Paragraph', WD_STYLE_TYPE.PARAGRAPH)
                        first_param_style.base_style = body_style
                    else:
                        styles['First Paragraph'].base_style = body_style
                    
                    # Create a temporary compiled reference doc in dist/
                    dist_ref = self.output_file.parent / 'temp_reference.docx'
                    doc.save(dist_ref)
                    reference_doc = dist_ref
        except ImportError:
            pass # python-docx not installed, silently fallback
        except Exception as e:
            print(f"Warning: Failed to dynamically map Pandoc text styles ({str(e)})")

        cmd = [
            'pandoc',
            str(self.output_file),
            '-o', str(docx_output)
        ]

        if reference_doc.exists():
            cmd.extend(['--reference-doc', str(reference_doc)])
            print(f"Using reference template: {reference_doc.name}")
        else:
            print(f"Warning: Reference template '{reference_doc}' not found. Using Pandoc default.")

        print("Converting to DOCX...")
        try:
            result = subprocess.run(cmd, capture_output=True, text=True, check=True)
            print(f"✅ Successfully created: {docx_output}")
            return True
        except FileNotFoundError:
            print("Error: 'pandoc' command not found. Please install Pandoc (https://pandoc.org/installing.html).")
            return False
        except subprocess.CalledProcessError as e:
            print(f"Error during Pandoc conversion:\n{e.stderr}")
            return False

    def get_stats(self) -> Dict:
        """Get build statistics."""
        chapters = self.find_chapters()
        return {
            'chapter_count': len(chapters),
            'footnote_count': len(self.processor.used_numbers),
            'chapters': [c.name for c in sorted(chapters)]
        }


def main():
    parser = argparse.ArgumentParser(description='Build book from chapters')
    parser.add_argument('--draft', action='store_true', help='Add draft markers')
    parser.add_argument('--watch', action='store_true', help='Watch for changes')
    parser.add_argument('--stats', action='store_true', help='Show statistics')
    parser.add_argument('--lang', choices=['de', 'en'], default='de', help='Book language (de/en)')
    parser.add_argument('--docx', action='store_true', help='Convert output to DOCX using the "tools/template_5x8.docx" template')
    args = parser.parse_args()

    repo_root = Path(__file__).parent
    chapters_dir = repo_root / 'chapters'
    
    # Store output in dist/ folder
    dist_dir = repo_root / 'dist'
    dist_dir.mkdir(exist_ok=True)
    output_file = dist_dir / 'book.md'

    builder = BookBuilder(chapters_dir, output_file)

    if args.stats:
        stats = builder.get_stats()
        print(json.dumps(stats, indent=2))
        return

    if args.watch:
        try:
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler

            class ChapterHandler(FileSystemEventHandler):
                def __init__(self, builder):
                    self.builder = builder
                    self.debounce = {}

                def on_modified(self, event):
                    if event.src_path.endswith('.md'):
                        import time
                        now = time.time()
                        if event.src_path in self.debounce and now - self.debounce[event.src_path] < 1:
                            return
                        self.debounce[event.src_path] = now
                        print(f"\nChanged: {event.src_path}")
                        self.builder.build(draft=args.draft, lang=args.lang)

            handler = ChapterHandler(builder)
            observer = Observer()
            observer.schedule(handler, str(chapters_dir), recursive=False)
            observer.start()
            print(f"Watching {chapters_dir} for changes...")
            print("Press Ctrl+C to stop")
            observer.join()
        except ImportError:
            print("Install watchdog to use --watch: pip install watchdog")
            sys.exit(1)
    else:
        success = builder.build(draft=args.draft, lang=args.lang)
        if success and args.docx:
            ref_doc = repo_root / "tools" / "template_5x8.docx"
            success = builder.convert_to_docx(ref_doc)
        
        sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
