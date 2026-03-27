import sounddevice as sd
import soundfile as sf
import numpy as np
import time

def record_test_clip():
    """
    Simple script to record a short guitar test clip.
    Recommended: Play a sustained power chord or simple riff, then silence.
    """
    print("Podophile Guitar Recording Test")
    print("This will record for 20 seconds.")
    print("Play some sustained notes or a simple riff, then leave silence at the end.")
    print("Press Ctrl+C to stop early.\n")

    sample_rate = 44100
    duration = 20.0          # seconds
    filename = "test_guitar.wav"

    print(f"Recording to: {filename}")
    print("Go ahead and play your guitar...\n")

    try:
        print("Recording started...")
        recording = sd.rec(
            int(duration * sample_rate),
            samplerate=sample_rate,
            channels=1,
            dtype='float32',
            device=0          # Change to None if you prefer default device
        )

        # Show a simple progress indicator
        for i in range(int(duration)):
            time.sleep(1)
            print(f"  → Recording... {i+1:2d}/{int(duration)} seconds", end="\r")

        sd.wait()  # Wait until recording is finished

        # Save the file
        sf.write(filename, recording, sample_rate)
        print(f"\n\n✅ Recording saved as '{filename}'")
        print(f"   Duration: {duration} seconds")
        print(f"   Sample rate: {sample_rate} Hz")
        print(f"   Channels: 1 (mono)")

    except KeyboardInterrupt:
        print("\n\nRecording stopped early by user.")
        # Still save what we have
        if 'recording' in locals():
            sf.write(filename, recording[:len(recording)//2], sample_rate)  # save partial
            print(f"Partial recording saved as '{filename}'")
    except Exception as e:
        print(f"Error during recording: {e}")

if __name__ == "__main__":
    record_test_clip()