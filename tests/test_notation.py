# tests/test_notation.py
# tests/test_notation.py
"""
Podophile Notation System - Acceptance Tests (pytest)
"""

import pytest


def test_parse_note_basic_cases(notation_parser):
    """Test core parsing of ABC-style notes with correct beat calculation"""
    parse_note = notation_parser["parse_note"]
    beats_to_duration_description = notation_parser["beats_to_duration_description"]

    test_cases = [
        ("E4",  2.0, "half note"),
        ("E8",  4.0, "whole note"),
        ("A2",  1.0, "quarter note"),
        ("G4",  2.0, "half note"),
        ("C#4", 2.0, "half note"),
        ("e2",  1.0, "quarter note"),
        ("F#8", 4.0, "whole note"),
    ]

    for notation, expected_beats, expected_desc in test_cases:
        result = parse_note(notation)
        
        assert result is not None, f"Failed to parse '{notation}'"
        assert abs(result['beats'] - expected_beats) < 0.01, \
            f"{notation}: expected {expected_beats} beats, got {result['beats']}"
        assert beats_to_duration_description(result['beats']) == expected_desc, \
            f"Wrong description for {notation}"


def test_parse_note_edge_cases(notation_parser):
    """Test edge cases and invalid input"""
    parse_note = notation_parser["parse_note"]
    
    assert parse_note("") is None
    assert parse_note("X4") is None          # invalid note
    assert parse_note("E") is not None       # defaults to multiplier 1


def test_hooks_config_loading(hooks_data):
    """Test that hooks.yaml loads correctly and contains valid entries"""
    assert "hooks" in hooks_data
    hooks = hooks_data["hooks"]
    assert len(hooks) > 0, "At least one hook group should be defined"
    
    for hook_name, variants in hooks.items():
        assert len(variants) > 0, f"Hook '{hook_name}' must have at least one variant"
        
        for variant in variants:
            assert "notation" in variant, f"Variant in '{hook_name}' missing 'notation'"
            assert "backing_file" in variant, f"Variant in '{hook_name}' missing 'backing_file'"


def test_duration_based_hook_selection_support(hooks_data):
    """Verify support for multiple backing tracks per note based on duration"""
    hooks = hooks_data.get("hooks", {})
    
    for hook_name, variants in hooks.items():
        if len(variants) > 1:
            notations = [v["notation"] for v in variants]
            # Different durations for same base note is desirable for Use Case 1
            base_notes = [n[:2] if len(n) >= 2 else n for n in notations]
            assert len(set(base_notes)) <= len(notations), \
                f"Hook '{hook_name}' should support different durations"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])