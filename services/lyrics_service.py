"""
Lyrics Service - Fetch and structure lyrics from Musixmatch
"""
import sys
import os
# Add parent directory to path to import existing modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lyrics_fetcher import fetch_lyrics
from main import detect_song_structure


def fetch_and_structure_lyrics(song: str, artist: str) -> dict:
    """
    Fetch lyrics from Musixmatch and detect song structure.
    
    Args:
        song: Song name
        artist: Artist name
        
    Returns:
        Dictionary with:
        {
            'title': str,
            'artist': str,
            'lines': List[ChordedLine]  # With structure detection applied
        }
    """
    print(f"  Fetching lyrics for: {artist} - {song}")
    
    # Fetch lyrics using existing function
    lyrics = fetch_lyrics(song, artist)
    
    if not lyrics:
        print(f"  WARNING: No lyrics found via Musixmatch, Gemini will extract from audio")
        # Create a placeholder so we can still proceed
        from lyrics_fetcher import LyricLine
        lyrics = [LyricLine(text="[Lyrics will be extracted from audio by Gemini]", line_number=0)]
    else:
        print(f"  Found {len(lyrics)} lines of lyrics")
    
    # Apply structure detection (adds spacing between sections)
    chorded_lines = detect_song_structure(lyrics)
    
    print(f"  Processed {len(chorded_lines)} formatted lines")
    
    return {
        'title': song,
        'artist': artist,
        'lines': chorded_lines
    }


if __name__ == "__main__":
    # Test
    if len(sys.argv) >= 3:
        song = sys.argv[1]
        artist = sys.argv[2]
        data = fetch_and_structure_lyrics(song, artist)
        print(f"\nSuccess! Found {len(data['lines'])} lines")
        print("\nFirst 5 lines:")
        for i, line in enumerate(data['lines'][:5]):
            print(f"  {i+1}. {line.lyrics}")
    else:
        print("Usage: python lyrics_service.py 'song name' 'artist name'")
