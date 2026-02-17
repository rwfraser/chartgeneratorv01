"""
Ultimate Guitar chord chart scraper.
Provides more accurate chord detection than audio analysis.
"""
import re
import requests
from bs4 import BeautifulSoup
from urllib.parse import quote
from dataclasses import dataclass

try:
    from lyrics_fetcher import clean_title as clean_youtube_title
except ImportError:
    # Fallback if lyrics_fetcher not available
    def clean_youtube_title(title: str, artist: str = "") -> str:
        return title


@dataclass
class ChordPosition:
    """A chord with its position in the lyrics."""
    chord: str
    line_number: int
    char_position: int


def search_ultimate_guitar(song_title: str, artist: str = "") -> str | None:
    """
    Search Ultimate Guitar for a song and return the best chord chart URL.
    
    Args:
        song_title: Song title (may include YouTube metadata)
        artist: Artist name (optional, improves accuracy)
        
    Returns:
        URL of the chord chart or None if not found
    """
    # Clean YouTube artifacts from title
    cleaned_title = clean_youtube_title(song_title, artist)
    
    # Build search query
    if artist:
        query = f"{artist} {cleaned_title}"
    else:
        query = cleaned_title
    
    query = query.strip()
    search_url = f"https://www.ultimate-guitar.com/search.php?search_type=title&value={quote(query)}"
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate, br',
        'DNT': '1',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Cache-Control': 'max-age=0',
    }
    
    try:
        print(f"Searching Ultimate Guitar for: {query}")
        
        # Create session to handle cookies
        session = requests.Session()
        session.headers.update(headers)
        
        response = session.get(search_url, timeout=15, allow_redirects=True)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Ultimate Guitar loads results via JavaScript, so we need to parse the JSON data
        # Look for the store data in script tags
        scripts = soup.find_all('script')
        for script in scripts:
            if script.string and 'window.UGAPP.store.page' in script.string:
                # Extract JSON data
                match = re.search(r'window\.UGAPP\.store\.page\s*=\s*({.*?});', script.string, re.DOTALL)
                if match:
                    import json
                    data = json.loads(match.group(1))
                    
                    # Navigate to results
                    results = data.get('data', {}).get('results', [])
                    
                    # Find first chord chart (type 'Chords')
                    for result in results:
                        if result.get('type') == 'Chords':
                            tab_url = result.get('tab_url')
                            song = result.get('song_name', 'Unknown')
                            artist_name = result.get('artist_name', 'Unknown')
                            print(f"Found: {song} by {artist_name}")
                            return tab_url
        
        print("No chord charts found on Ultimate Guitar")
        return None
        
    except Exception as e:
        print(f"Error searching Ultimate Guitar: {e}")
        return None


def parse_chord_chart(url: str) -> list[ChordPosition] | None:
    """
    Parse a chord chart from Ultimate Guitar.
    
    Args:
        url: URL of the chord chart page
        
    Returns:
        List of ChordPosition objects or None if parsing fails
    """
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
    }
    
    try:
        print(f"Fetching chord chart from Ultimate Guitar...")
        response = requests.get(url, headers=headers, timeout=10)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Find the tab content in the page data
        scripts = soup.find_all('script')
        for script in scripts:
            if script.string and 'window.UGAPP.store.page' in script.string:
                match = re.search(r'window\.UGAPP\.store\.page\s*=\s*({.*?});', script.string, re.DOTALL)
                if match:
                    import json
                    data = json.loads(match.group(1))
                    
                    # Get the tab content
                    tab_content = data.get('data', {}).get('tab_view', {}).get('wiki_tab', {}).get('content', '')
                    
                    if tab_content:
                        return parse_chord_content(tab_content)
        
        print("Could not extract chord chart content")
        return None
        
    except Exception as e:
        print(f"Error parsing chord chart: {e}")
        return None


def parse_chord_content(content: str) -> list[ChordPosition]:
    """
    Parse chord positions from tab content.
    
    Args:
        content: Raw tab content text
        
    Returns:
        List of ChordPosition objects
    """
    chord_positions = []
    lines = content.split('\n')
    
    # Chord pattern: matches common chord notations
    chord_pattern = re.compile(r'\b([A-G][#b]?(?:maj|min|m|sus|dim|aug|add)?[0-9]?(?:/[A-G][#b]?)?)\b')
    
    line_number = 0
    for i, line in enumerate(lines):
        # Skip empty lines and section markers
        if not line.strip() or line.strip().startswith('['):
            continue
        
        # Check if this line contains chords (lines with mostly chord symbols)
        potential_chords = chord_pattern.findall(line)
        
        # If the line has chords and limited other text, treat it as a chord line
        if potential_chords and len(line.strip()) < 100:
            # Find position of each chord
            for match in chord_pattern.finditer(line):
                chord = match.group(1)
                position = match.start()
                
                chord_positions.append(ChordPosition(
                    chord=chord,
                    line_number=line_number,
                    char_position=position
                ))
        else:
            # This is a lyric line
            line_number += 1
    
    return chord_positions


def extract_chord_progression(positions: list[ChordPosition]) -> list[str]:
    """
    Extract unique chord progression in order of appearance.
    
    Args:
        positions: List of ChordPosition objects
        
    Returns:
        List of unique chord names in order
    """
    seen = set()
    progression = []
    
    for pos in positions:
        if pos.chord not in seen:
            seen.add(pos.chord)
            progression.append(pos.chord)
    
    return progression


def get_chords_from_ultimate_guitar(song_title: str, artist: str = "") -> tuple[list[str], list[ChordPosition]] | None:
    """
    Get chord chart from Ultimate Guitar.
    
    Args:
        song_title: Song title
        artist: Artist name
        
    Returns:
        Tuple of (chord_progression, chord_positions) or None if not found
    """
    # Search for the song
    url = search_ultimate_guitar(song_title, artist)
    if not url:
        return None
    
    # Parse the chord chart
    positions = parse_chord_chart(url)
    if not positions:
        return None
    
    # Extract progression
    progression = extract_chord_progression(positions)
    
    print(f"Extracted {len(progression)} unique chords: {', '.join(progression)}")
    return progression, positions


if __name__ == "__main__":
    # Test the scraper
    title = input("Enter song title: ")
    artist = input("Enter artist: ")
    
    result = get_chords_from_ultimate_guitar(title, artist)
    if result:
        progression, positions = result
        print(f"\nChord progression: {' - '.join(progression)}")
        print(f"\nTotal chord positions found: {len(positions)}")
        if positions[:5]:
            print("\nFirst 5 chord positions:")
            for pos in positions[:5]:
                print(f"  Line {pos.line_number}, Pos {pos.char_position}: {pos.chord}")
