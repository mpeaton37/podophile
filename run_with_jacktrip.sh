#!/bin/bash

source .venv/bin/activate

export PODO_CONFIG="$(pwd)/config/config.yaml"
export PYTHONPATH="$(pwd)/src:$(pwd):$PYTHONPATH"

echo "=== Podophile + JackTrip + RTP MIDI ==="
echo "PYTHONPATH : $PYTHONPATH"
echo "====================================="

cd src
python main.py