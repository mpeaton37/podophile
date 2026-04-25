# src/notes.py
"""
Complete musical note definitions and filename mapping for the Kaggle guitar single-note dataset.
This is the single source of truth for expected notes and frequencies.
"""

NOTE_LIBRARY = {
    'E2':  {'center': 82.41, 'tolerance': 6.0},
    'F2':  {'center': 87.31, 'tolerance': 6.0},
    'F#2': {'center': 92.50, 'tolerance': 6.0},
    'G2':  {'center': 98.00, 'tolerance': 6.5},
    'G#2': {'center': 103.83, 'tolerance': 6.5},
    'A2':  {'center': 110.00, 'tolerance': 7.0},
    'A#2': {'center': 116.54, 'tolerance': 7.0},
    'B2':  {'center': 123.47, 'tolerance': 7.0},
    'C3':  {'center': 130.81, 'tolerance': 7.5},
    'C#3': {'center': 138.59, 'tolerance': 7.5},
    'D3':  {'center': 146.83, 'tolerance': 8.0},
    'D#3': {'center': 155.56, 'tolerance': 8.0},
    'E3':  {'center': 164.81, 'tolerance': 8.5},
    'F3':  {'center': 174.61, 'tolerance': 8.5},
    'F#3': {'center': 185.00, 'tolerance': 9.0},
    'G3':  {'center': 196.00, 'tolerance': 9.0},
    'G#3': {'center': 207.65, 'tolerance': 9.5},
    'A3':  {'center': 220.00, 'tolerance': 9.5},
    'A#3': {'center': 233.08, 'tolerance': 10.0},
    'B3':  {'center': 246.94, 'tolerance': 10.0},
    'C4':  {'center': 261.63, 'tolerance': 10.5},
    'C#4': {'center': 277.18, 'tolerance': 11.0},
    'D4':  {'center': 293.66, 'tolerance': 11.0},
    'D#4': {'center': 311.13, 'tolerance': 11.5},
    'E4':  {'center': 329.63, 'tolerance': 12.0},
    'F4':  {'center': 349.23, 'tolerance': 12.0},
    'F#4': {'center': 369.99, 'tolerance': 13.0},
    'G4':  {'center': 392.00, 'tolerance': 13.0},
    'G#4': {'center': 415.30, 'tolerance': 14.0},
    'A4':  {'center': 440.00, 'tolerance': 14.0},
    'A#4': {'center': 466.16, 'tolerance': 15.0},
    'B4':  {'center': 493.88, 'tolerance': 15.0},
    'C5':  {'center': 523.25, 'tolerance': 16.0},
    'C#5': {'center': 554.37, 'tolerance': 16.0},
    'D5':  {'center': 587.33, 'tolerance': 17.0},
    'D#5': {'center': 622.25, 'tolerance': 17.0},
    'E5':  {'center': 659.25, 'tolerance': 18.0},
    'F5':  {'center': 698.46, 'tolerance': 18.0},
    'F#5': {'center': 739.99, 'tolerance': 19.0},
    'G5':  {'center': 783.99, 'tolerance': 19.0},
    'G#5': {'center': 830.61, 'tolerance': 20.0},
    'A5':  {'center': 880.00, 'tolerance': 20.0},
    'A#5': {'center': 932.33, 'tolerance': 21.0},
    'B5':  {'center': 987.77, 'tolerance': 21.0},
    'C6':  {'center': 1046.50, 'tolerance': 22.0},
    'C#6': {'center': 1108.73, 'tolerance': 22.0},
    'D6':  {'center': 1174.66, 'tolerance': 23.0},
    'D#6': {'center': 1244.51, 'tolerance': 23.0},
    'E6':  {'center': 1318.51, 'tolerance': 24.0},
}

def filename_to_expected_note_and_freq(filename: str) -> tuple[str, float]:
    """Complete mapping for all files in the Kaggle guitar single-note dataset."""
    parts = filename.replace('.wave','').split('_')
    if len(parts) < 2:
        return ("Unknown", 0.0)

    string_id = parts[0]
    fret_string = parts[1] 
    string_fret = f"{string_id}_{fret_string}"


    note_map = {
        # E6 string (low E)
        'E6_0': ('E2', 82.41), 'E6_1': ('F2', 87.31), 'E6_2': ('F#2', 92.50),
        'E6_3': ('G2', 98.00), 'E6_4': ('G#2', 103.83), 'E6_5': ('A2', 110.00),
        'E6_6': ('A#2', 116.54), 'E6_7': ('B2', 123.47), 'E6_8': ('C3', 130.81),
        'E6_9': ('C#3', 138.59), 'E6_10': ('D3', 146.83), 'E6_11': ('D#3', 155.56),
        'E6_12': ('E3', 164.81), 'E6_13': ('F3', 174.61), 'E6_14': ('F#3', 185.00),
        'E6_15': ('G3', 196.00), 'E6_16': ('G#3', 207.65), 'E6_17': ('A3', 220.00),
        'E6_18': ('A#3', 233.08),

        # A5 string
        'A5_0': ('A2', 110.00), 'A5_1': ('A#2', 116.54), 'A5_2': ('B2', 123.47),
        'A5_3': ('C3', 130.81), 'A5_4': ('C#3', 138.59), 'A5_5': ('D3', 146.83),
        'A5_6': ('D#3', 155.56), 'A5_7': ('E3', 164.81), 'A5_8': ('F3', 174.61),
        'A5_9': ('F#3', 185.00), 'A5_10': ('G3', 196.00), 'A5_11': ('G#3', 207.65),
        'A5_12': ('A3', 220.00), 'A5_13': ('A#3', 233.08), 'A5_14': ('B3', 246.94),
        'A5_15': ('C4', 261.63), 'A5_16': ('C#4', 277.18), 'A5_17': ('D4', 293.66),
        'A5_18': ('D#4', 311.13),

        # D4 string
        'D4_0': ('D3', 146.83), 'D4_1': ('D#4', 144.56), 'D4_2': ('E3', 164.81),
        'D4_3': ('F3', 174.61), 'D4_4': ('F#3', 185.00), 'D4_5': ('G3', 196.00),
        'D4_6': ('G#3', 207.65), 'D4_7': ('A3', 220.00), 'D4_8': ('A#3', 233.08),
        'D4_9': ('B3', 246.94), 'D4_10': ('C4', 261.63), 'D4_11': ('C#4', 277.18),
        'D4_12': ('D4', 293.66), 'D4_13': ('D#4', 311.13), 'D4_14': ('E4', 329.63),
        'D4_15': ('F4', 349.23), 'D4_16': ('F#4', 369.99), 'D4_17': ('G4', 392.00),
        'D4_18': ('G#4', 415.30),

        # G3 string
        'G3_0': ('G3', 196.00), 'G3_1': ('G#3', 207.65), 'G3_2': ('A3', 220.00),
        'G3_3': ('A#3', 233.08), 'G3_4': ('B3', 246.94), 'G3_5': ('C4', 261.63),
        'G3_6': ('C#4', 277.18), 'G3_7': ('D4', 293.66), 'G3_8': ('D#4', 311.13),
        'G3_9': ('E4', 329.63), 'G3_10': ('F4', 349.23), 'G3_11': ('F#4', 369.99),
        'G3_12': ('G4', 392.00), 'G3_13': ('G#4', 415.30), 'G3_14': ('A4', 440.00),
        'G3_15': ('A#4', 466.16), 'G3_16': ('B4', 493.88), 'G3_17': ('C5', 523.25),
        'G3_18': ('C#5', 554.37),

        # B2 string - now complete up to fret 18
        'B2_0': ('B3', 246.94), 'B2_1': ('C4', 261.63), 'B2_2': ('C#4', 277.18),
        'B2_3': ('D4', 293.66), 'B2_4': ('D#4', 311.13), 'B2_5': ('E4', 329.63),
        'B2_6': ('F4', 349.23), 'B2_7': ('F#4', 369.99), 'B2_8': ('G4', 392.00),
        'B2_9': ('G#4', 415.30), 'B2_10': ('A4', 440.00), 'B2_11': ('A#4', 466.16),
        'B2_12': ('B4', 493.88), 'B2_13': ('C5', 523.25), 'B2_14': ('C#5', 554.37),
        'B2_15': ('D5', 587.33), 'B2_16': ('D#5', 622.25), 'B2_17': ('E5', 659.25),
        'B2_18': ('F5', 698.46),

        # E1 string (high E)
        'E1_0': ('E4', 329.63), 'E1_1': ('F4', 349.23), 'E1_2': ('F#4', 369.99),
        'E1_3': ('G4', 392.00), 'E1_4': ('G#4', 415.30), 'E1_5': ('A4', 440.00),
        'E1_6': ('A#4', 466.16), 'E1_7': ('B4', 493.88), 'E1_8': ('C5', 523.25),
        'E1_9': ('C#5', 554.37), 'E1_10': ('D5', 587.33), 'E1_11': ('D#5', 622.25),
        'E1_12': ('E5', 659.25), 'E1_13': ('F5', 698.46), 'E1_14': ('F#5', 739.99),
        'E1_15': ('G5', 783.99), 'E1_16': ('G#5', 830.61), 'E1_17': ('A5', 880.00),
        'E1_18': ('A#5', 932.33),
    }
    
    if string_fret in note_map:
        return note_map[string_fret]
    
    # Fallbacks
    if parts[0].startswith('E6'): return ('E2', 82.41)
    if parts[0].startswith('A5'): return ('A2', 110.00)
    if parts[0].startswith('D4'): return ('D4', 293.66)
    if parts[0].startswith('G3'): return ('G3', 196.00)
    if parts[0].startswith('B2'): return ('B3', 246.94)
    if parts[0].startswith('E1'): return ('E4', 329.63)



    return ("Unknown", 0.0)

import numpy as np

def freq_to_midi_note(freq: float) -> int:
    """Convert frequency in Hz to MIDI note number (69 = A4 = 440Hz)."""
    if freq <= 20.0:
        return -1
    return int(round(69 + 12 * np.log2(freq / 440.0)))