# tests/conftest.py
"""
Shared pytest fixtures and configuration for Podophile tests.

This ensures consistent path handling across all tests when running from project root.
"""

import os
import sys
import pytest
import yaml

# === Global project paths ===
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(PROJECT_ROOT, "src")
CONFIG_DIR = os.path.join(PROJECT_ROOT, "config")


# Add src/ to Python path for all tests automatically
sys.path.insert(0, SRC_DIR)


@pytest.fixture(scope="session")
def project_root():
    """Return the absolute path to the project root."""
    return PROJECT_ROOT


@pytest.fixture(scope="session")
def config_dir():
    """Return the path to the config/ directory."""
    return CONFIG_DIR


@pytest.fixture(scope="session")
def hooks_data():
    """Load hooks.yaml once per test session."""
    hooks_path = os.path.join(CONFIG_DIR, "hooks.yaml")
    
    if not os.path.exists(hooks_path):
        pytest.fail(
            f"hooks.yaml not found at {hooks_path}\n"
            f"Please ensure config/hooks.yaml exists in the project root."
        )
    
    with open(hooks_path, "r") as f:
        data = yaml.safe_load(f)
    
    if not data or "hooks" not in data:
        pytest.fail("hooks.yaml must contain a 'hooks' section.")
    
    return data


@pytest.fixture
def notation_parser():
    """Import and return the notation functions for convenience."""
    from notation import parse_note, beats_to_duration_description, get_config_path
    return {
        "parse_note": parse_note,
        "beats_to_duration_description": beats_to_duration_description,
        "get_config_path": get_config_path,
    }