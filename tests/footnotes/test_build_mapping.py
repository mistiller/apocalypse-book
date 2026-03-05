import pytest
from tools.footnote_manager import build_mapping


def test_build_mapping_basic():
    chapter_files = ['chapters/ch1.md', 'chapters/ch2.md']
    chapter_defs = {
        'chapters/ch1.md': {'a': 'def A', 'b': 'def B'},
        'chapters/ch2.md': {'c': 'def C'}
    }
    chapter_refs = {
        'chapters/ch1.md': ['a', 'x'],
        'chapters/ch2.md': ['c', 'y']
    }
    global_defs = {'y': 'global Y', 'z': 'global Z'}

    mapping, defs_by_num, next_num = build_mapping(chapter_files, chapter_defs, chapter_refs, global_defs, global_footnotes_path='chapters/footnotes.md', start=1)

    # Expect order: a, b (from ch1 defs), x (ref), c (ch2 def), y (ref from global), z (remaining global)
    expected_names = ['a', 'b', 'x', 'c', 'y', 'z']
    assert [defs_by_num[i+1]['name'] for i in range(len(expected_names))] == expected_names

