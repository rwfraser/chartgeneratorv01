"""
Improved Lyrics & Chords Service
Uses Genius API + Ultimate Guitar for best quality, Gemini as fallback
"""
import os
import sys
from dotenv import load_dotenv

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lyrics_fetcher import LyricLine, fetch_lyrics as fetch_musixmatch
from main import detect_song_structure
from ultimate_guitar_scraper import get_chords_from_ultimate_guitar

load_dotenv()


def fetch_lyrics_from_genius(song: str, artist: str) -> list[LyricLine]:
    """
    Fetch lyrics from Genius API (primary source - most reliable).
    
    Args:
        song: Song name
        artist: Artist name
        
    Returns:
        List of LyricLine objects
    """
    try:
        import lyricsgenius
        
        api_key = os.getenv('GENIUS_API_KEY')
        if not api_key:
            print("  No GENIUS_API_KEY found, skipping Genius")
            return []
        
        print(f"  Searching Genius for: {artist} - {song}")
        
        genius = lyricsgenius.Genius(api_key, verbose=False, remove_section_headers=False)
        genius.timeout = 10
        genius.sleep_time = 0.2
        
        # Search for the song
        result = genius.search_song(song, artist)
        
        if not result or not result.lyrics:
            print("  No lyrics found on Genius")
            return []
        
        # Parse lyrics into LyricLine objects
        lyrics_text = result.lyrics
        lines = []
        for i, line in enumerate(lyrics_text.split('\n')):
            line = line.strip()
            # Remove the "Embed" and "You might also like" artifacts
            if line and line not in ['Embed', 'You might also like']:
                lines.append(LyricLine(text=line, line_number=i))
        
        print(f"  Found {len(lines)} lines of lyrics from Genius")
        return lines
        
    except Exception as e:
        print(f"  Error fetching from Genius: {e}")
        return []


def fetch_lyrics_multi_source(song: str, artist: str) -> list[LyricLine]:
    """
    Try multiple sources for lyrics in priority order.
    
    Priority:
    1. Genius API (most reliable)
    2. Musixmatch scraper (fallback)
    
    Args:
        song: Song name
        artist: Artist name
        
    Returns:
        List of LyricLine objects
    """
    # Try Genius first
    lyrics = fetch_lyrics_from_genius(song, artist)
    if lyrics:
        return lyrics
    
    # Fall back to Musixmatch
    print("  Trying Musixmatch as fallback...")
    lyrics = fetch_musixmatch(song, artist)
    if lyrics:
        return lyrics
    
    print("  No lyrics found from any source")
    return []


def get_chord_chart_text_from_ug(song: str, artist: str) -> str | None:
    """
    Get full chord chart text from Ultimate Guitar.
    
    Args:
        song: Song name
        artist: Artist name
        
    Returns:
        Chord chart as text or None
    """
    try:
        print(f"  Fetching chord chart from Ultimate Guitar...")
        from ultimate_guitar_scraper import search_ultimate_guitar, parse_chord_chart
        
        # Search for the song
        url = search_ultimate_guitar(song, artist)
        if not url:
            return None
        
        # We need to get the full tab content, not just positions
        import requests
        from bs4 import BeautifulSoup
        import re
        import json
        
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find the tab content
        scripts = soup.find_all('script')
        for script in scripts:
            if script.string and 'window.UGAPP.store.page' in script.string:
                match = re.search(r'window\.UGAPP\.store\.page\s*=\s*({.*?});', script.string, re.DOTALL)
                if match:
                    data = json.loads(match.group(1))
                    tab_content = data.get('data', {}).get('tab_view', {}).get('wiki_tab', {}).get('content', '')
                    
                    if tab_content:
                        print(f"  Successfully fetched chord chart from Ultimate Guitar")
                        return tab_content
        
        return None
        
    except Exception as e:
        print(f"  Error fetching from Ultimate Guitar: {e}")
        return None


def fetch_and_structure_lyrics(song: str, artist: str) -> dict:
    """
    Fetch lyrics using best available source and detect structure.
    
    Args:
        song: Song name
        artist: Artist name
        
    Returns:
        Dictionary with title, artist, and structured lines
    """
    print(f"  Fetching lyrics for: {artist} - {song}")
    
    # Try multi-source lyrics fetch
    lyrics = fetch_lyrics_multi_source(song, artist)
    
    if not lyrics:
        print(f"  WARNING: No lyrics found, using placeholder")
        lyrics = [LyricLine(text="[Lyrics will be extracted from audio by Gemini]", line_number=0)]
    
    # Apply structure detection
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
        
        print("\n=== Testing Lyrics Fetch ===")
        data = fetch_and_structure_lyrics(song, artist)
        print(f"\nFound {len(data['lines'])} structured lines")
        
        print("\n=== Testing Ultimate Guitar Chords ===")
        chord_chart = get_chord_chart_text_from_ug(song, artist)
        if chord_chart:
            print(f"Chord chart length: {len(chord_chart)} characters")
            print("\nFirst 500 characters:")
            print(chord_chart[:500])
        else:
            print("No chord chart found")
    else:
        print("Usage: python improved_lyrics_chords_service.py 'song' 'artist'")
