# Podophile

An AI-powered real-time guitar accompaniment system.

Podophile listens to your guitar playing, recognizes hooks and musical intent, and automatically triggers or generates backing tracks.

## Features

- Real-time audio processing with low latency
- Musical notation-based hook detection (E4, A2, G8, etc.)
- Duration-aware note triggering (Use Case 1)
- State machine with hysteresis and recovery logic
- Kalman filter-based estimation for confidence, tempo, and phase
- Modular architecture designed for future melodic sequences and generative backing

## Project Structure

podophile/
├── src/                    # Core application code
├── config/                 # Configuration files (hooks.yaml, config.yaml, ...)
├── tests/                  # pytest test suite
├── scripts/                # Utility and data generation scripts
├── datasets/               # Raw audio datasets
├── docs/                   # SDD.md, use_cases.md, etc.
├── README.md
├── pytest.ini
└── requirements.txt

## Quick Start

# Install dependencies
pip install -r requirements.txt

# Run tests
python -m pytest tests/ -v

# Run the main application
python src/main.py

## Current Status

- Notation parser with ABC-inspired syntax (E4 = half note, E8 = whole note)
- High-accuracy single note detection
- Pytest infrastructure with shared fixtures (conftest.py)
- Use Case 1: Single prolonged note + duration-based hook selection (in progress)

See docs/SDD.md and docs/use_cases.md for architecture and roadmap.

Built for guitarists who want a pedal that actually listens.