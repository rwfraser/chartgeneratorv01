"""
Chord detection using Moises API (primary) with librosa fallback.
"""
import os
from dataclasses import dataclass
from pathlib import Path

import librosa
import numpy as np

try:
    from moises_api import get_chords_from_moises, MoisesChord
    MOISES_AVAILABLE = True
except ImportError:
    MOISES_AVAILABLE = False


@dataclass
class ChordEvent:
    """A chord at a specific time."""
    chord: str
    start_sec: float
    end_sec: float
    
    @property
    def start_ms(self) -> int:
        return int(self.start_sec * 1000)
    
    @property
    def end_ms(self) -> int:
        return int(self.end_sec * 1000)


# Mapping from pitch class to chord name
PITCH_TO_CHORD = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def detect_chord_from_chroma(chroma_frame: np.ndarray, threshold: float = 0.15) -> str:
    """
    Detect chord from a single chroma frame using improved template matching.
    
    Args:
        chroma_frame: 12-element chroma vector
        threshold: Minimum activation threshold for pitch classes
        
    Returns:
        Chord name (e.g., 'C', 'Am', 'G7')
    """
    # Normalize the chroma frame
    chroma_norm = chroma_frame / (np.sum(chroma_frame) + 1e-10)
    
    # Find active pitch classes (above threshold)
    active_pitches = np.where(chroma_norm > threshold)[0]
    
    if len(active_pitches) == 0:
        # No strong pitches, use strongest one
        root = np.argmax(chroma_norm)
        return PITCH_TO_CHORD[root]
    
    # Find root (strongest pitch)
    root = active_pitches[np.argmax(chroma_norm[active_pitches])]
    
    # Check for major/minor/seventh patterns
    major_third = (root + 4) % 12
    minor_third = (root + 3) % 12
    perfect_fifth = (root + 7) % 12
    minor_seventh = (root + 10) % 12
    major_seventh = (root + 11) % 12
    
    # Determine chord quality
    has_major_third = chroma_norm[major_third] > threshold * 0.7
    has_minor_third = chroma_norm[minor_third] > threshold * 0.7
    has_fifth = chroma_norm[perfect_fifth] > threshold * 0.5
    has_minor_seventh = chroma_norm[minor_seventh] > threshold * 0.6
    has_major_seventh = chroma_norm[major_seventh] > threshold * 0.6
    
    chord_name = PITCH_TO_CHORD[root]
    
    # Determine if major or minor
    if has_minor_third and not has_major_third:
        chord_name += "m"
    elif has_major_third and has_minor_seventh:
        chord_name += "7"
    elif has_major_third and has_major_seventh:
        chord_name += "maj7"
    elif has_minor_third and has_minor_seventh:
        chord_name += "m7"
    
    return chord_name


def detect_chords_librosa(audio_path: str) -> list[ChordEvent]:
    """
    Improved chord detection using librosa with better algorithms.
    """
    print("Detecting chords with improved audio analysis...")
    
    # Load audio with better sample rate for chord detection
    y, sr = librosa.load(audio_path, sr=22050)
    
    # Use CQST (Constant-Q Transform) chroma for better frequency resolution
    hop_length = 2048
    chroma = librosa.feature.chroma_cqt(
        y=y, 
        sr=sr, 
        hop_length=hop_length,
        bins_per_octave=36  # Higher resolution
    )
    
    # Apply median filtering to reduce noise
    from scipy.ndimage import median_filter
    chroma = median_filter(chroma, size=(1, 9))
    
    # Normalize each frame
    chroma = librosa.util.normalize(chroma, axis=0)
    
    # Get frame times
    times = librosa.frames_to_time(
        np.arange(chroma.shape[1]), sr=sr, hop_length=hop_length
    )
    
    events = []
    prev_chord = None
    chord_start = 0.0
    chord_confidence = []
    
    # Detect chord for each frame
    for i, frame in enumerate(chroma.T):
        chord = detect_chord_from_chroma(frame)
        
        # Track chord changes with hysteresis to avoid rapid switching
        if chord != prev_chord:
            if prev_chord is not None and times[i] - chord_start > 1.0:
                # Only add if chord lasted at least 1 second
                events.append(ChordEvent(
                    chord=prev_chord,
                    start_sec=chord_start,
                    end_sec=times[i]
                ))
            chord_start = times[i]
            prev_chord = chord
    
    # Add final chord
    if prev_chord is not None:
        events.append(ChordEvent(
            chord=prev_chord,
            start_sec=chord_start,
            end_sec=times[-1]
        ))
    
    # Further consolidation
    return consolidate_chords(events, min_duration=1.5)


def normalize_chord_name(chord: str) -> str:
    """Normalize chord name to standard format."""
    # Replace common variations
    chord = chord.replace("min", "m")
    chord = chord.replace("maj", "")
    chord = chord.replace("Db", "C#")
    chord = chord.replace("Eb", "D#")
    chord = chord.replace("Gb", "F#")
    chord = chord.replace("Ab", "G#")
    chord = chord.replace("Bb", "A#")
    return chord


def consolidate_chords(events: list[ChordEvent], min_duration: float = 1.0) -> list[ChordEvent]:
    """
    Consolidate very short chord events and merge consecutive same chords.
    """
    if not events:
        return events
    
    consolidated = []
    current = events[0]
    
    for event in events[1:]:
        if event.chord == current.chord:
            # Extend current chord
            current = ChordEvent(
                chord=current.chord,
                start_sec=current.start_sec,
                end_sec=event.end_sec
            )
        else:
            # Only keep chords longer than min_duration
            if current.end_sec - current.start_sec >= min_duration:
                consolidated.append(current)
            current = event
    
    # Don't forget the last chord
    if current.end_sec - current.start_sec >= min_duration:
        consolidated.append(current)
    
    return consolidated


def convert_moises_chords(moises_chords: list) -> list[ChordEvent]:
    """
    Convert Moises API chords to ChordEvent objects.
    
    Args:
        moises_chords: List of MoisesChord objects
        
    Returns:
        List of ChordEvent objects
    """
    events = []
    for mc in moises_chords:
        events.append(ChordEvent(
            chord=mc.chord,
            start_sec=mc.start_sec,
            end_sec=mc.end_sec
        ))
    return events


def detect_chords_moises(audio_path: str) -> list[ChordEvent] | None:
    """
    Detect chords using Moises API.
    
    Args:
        audio_path: Path to audio file
        
    Returns:
        List of ChordEvent objects or None if API unavailable/fails
    """
    if not MOISES_AVAILABLE:
        return None
    
    # Check if API key is available
    if not os.getenv("MOISES_API_KEY"):
        print("MOISES_API_KEY not set, skipping Moises API")
        return None
    
    try:
        moises_chords = get_chords_from_moises(audio_path)
        return convert_moises_chords(moises_chords)
    except Exception as e:
        print(f"Moises API error: {e}")
        return None


def detect_chords(audio_path: str, title: str = "", artist: str = "") -> list[ChordEvent]:
    """
    Detect chords using Moises API (primary) or librosa (fallback).
    
    Args:
        audio_path: Path to the audio file
        title: Song title (unused, kept for API compatibility)
        artist: Artist name (unused, kept for API compatibility)
        
    Returns:
        List of ChordEvent objects with timing information
    """
    if not Path(audio_path).exists():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    
    # Try Moises API first
    if MOISES_AVAILABLE and os.getenv("MOISES_API_KEY"):
        print("\nUsing Moises API for professional chord detection...")
        events = detect_chords_moises(audio_path)
        if events:
            print(f"Moises API: Detected {len(events)} chords")
            return events
        print("Moises API failed, falling back to audio analysis")
    
    # Fall back to librosa
    print("\nUsing librosa audio analysis (less accurate)...")
    print("NOTE: For accurate results, set MOISES_API_KEY environment variable")
    events = detect_chords_librosa(audio_path)
    print(f"Chord detection complete: {len(events)} chord changes")
    return events


if __name__ == "__main__":
    test_path = input("Enter audio file path: ")
    chords = detect_chords(test_path)
    for chord in chords[:20]:
        print(f"[{chord.start_sec:.1f}s - {chord.end_sec:.1f}s] {chord.chord}")
