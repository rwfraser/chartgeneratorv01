"""
Merge detected chords with fetched lyrics.

Since lyrics from Musixmatch don't have word-level timestamps,
we distribute chords across lyrics based on song duration.
"""
from dataclasses import dataclass
from lyrics_fetcher import LyricLine
from chord_detector import ChordEvent


@dataclass
class ChordedLine:
    """A line of lyrics with chord annotations."""
    lyrics: str
    chords: list[tuple[int, str]]  # List of (character_position, chord_name)
    
    def get_chord_line(self) -> str:
        """Generate a chord line with proper spacing."""
        if not self.chords:
            return ""
        
        chord_line = [' '] * (len(self.lyrics) + 10)
        
        for pos, chord in self.chords:
            # Ensure position is within bounds
            pos = max(0, min(pos, len(self.lyrics)))
            for i, char in enumerate(chord):
                if pos + i < len(chord_line):
                    chord_line[pos + i] = char
        
        return ''.join(chord_line).rstrip()


def merge_chords_with_lyrics(
    lyrics: list[LyricLine], 
    chords: list[ChordEvent],
    song_duration_sec: float = 0
) -> list[ChordedLine]:
    """
    Merge chord events with lyric lines.
    
    Distributes chords proportionally across lyrics based on timing.
    
    Args:
        lyrics: List of lyric lines
        chords: List of detected chord events with timing
        song_duration_sec: Total song duration in seconds
        
    Returns:
        List of ChordedLine objects ready for PDF rendering
    """
    if not lyrics:
        return []
    
    if not chords:
        return [ChordedLine(lyrics=line.text, chords=[]) for line in lyrics]
    
    # Get unique chords in order of appearance
    unique_chords = []
    seen = set()
    for chord in chords:
        if chord.chord not in seen:
            unique_chords.append(chord)
            seen.add(chord.chord)
    
    chorded_lines = []
    total_lines = len(lyrics)
    
    if song_duration_sec > 0 and unique_chords:
        # Distribute chords based on their timing in the song
        time_per_line = song_duration_sec / total_lines
        
        last_chord = None
        for i, line in enumerate(lyrics):
            line_start = i * time_per_line
            line_end = (i + 1) * time_per_line
            
            line_chords = []
            for chord in unique_chords:
                if line_start <= chord.start_sec < line_end:
                    if chord.chord != last_chord:
                        line_chords.append((0, chord.chord))
                        last_chord = chord.chord
            
            chorded_lines.append(ChordedLine(
                lyrics=line.text,
                chords=line_chords
            ))
    else:
        # No duration - distribute unique chords evenly
        lines_per_chord = max(1, total_lines // len(unique_chords)) if unique_chords else total_lines
        chord_idx = 0
        
        for i, line in enumerate(lyrics):
            line_chords = []
            
            if i % lines_per_chord == 0 and chord_idx < len(unique_chords):
                line_chords.append((0, unique_chords[chord_idx].chord))
                chord_idx += 1
            
            chorded_lines.append(ChordedLine(
                lyrics=line.text,
                chords=line_chords
            ))
    
    return chorded_lines


if __name__ == "__main__":
    # Demo with mock data
    from lyrics_fetcher import LyricLine
    from chord_detector import ChordEvent
    
    lyrics = [
        LyricLine(text="Hello, is it me you're looking for?", line_number=0),
        LyricLine(text="I can see it in your eyes", line_number=1),
        LyricLine(text="I can see it in your smile", line_number=2),
        LyricLine(text="You're all I've ever wanted", line_number=3),
    ]
    
    chords = [
        ChordEvent("Am", 0, 10),
        ChordEvent("G", 10, 20),
        ChordEvent("F", 20, 30),
        ChordEvent("C", 30, 40),
    ]
    
    merged = merge_chords_with_lyrics(lyrics, chords, song_duration_sec=40)
    for line in merged:
        chord_line = line.get_chord_line()
        if chord_line:
            print(chord_line)
        print(line.lyrics)
        print()
