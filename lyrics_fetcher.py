"""
Lyrics fetching using Musixmatch API.
"""
import re
from dataclasses import dataclass
from musicxmatch_api import MusixMatchAPI


@dataclass
class LyricLine:
    """A line of lyrics."""
    text: str
    line_number: int


def clean_title(title: str, artist: str = "") -> str:
    """
    Clean up YouTube video title to extract just the song name.
    Removes common patterns like (Official Video), artist name, etc.
    """
    # Remove common YouTube patterns
    patterns = [
        r'\(Official [^)]*\)',  # (Official Video), (Official Audio), etc.
        r'\[Official [^]]*\]',
        r'\(Lyric [^)]*\)',
        r'\[Lyric [^]]*\]',
        r'\(Audio\)',
        r'\[Audio\]',
        r'\(Music Video\)',
        r'\[Music Video\]',
        r'\(HD\)',
        r'\[HD\]',
        r'\(4K\)',
        r'\[4K\]',
    ]
    
    cleaned = title
    for pattern in patterns:
        cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)
    
    # Remove artist name from title if present (case-insensitive)
    if artist:
        # Try "Artist - Song" format
        cleaned = re.sub(rf'^{re.escape(artist)}\s*[-–—]\s*', '', cleaned, flags=re.IGNORECASE)
        # Try "Artist: Song" format  
        cleaned = re.sub(rf'^{re.escape(artist)}\s*:\s*', '', cleaned, flags=re.IGNORECASE)
    
    # Clean up extra whitespace
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    
    return cleaned


def search_track(title: str, artist: str = "") -> dict | None:
    """
    Search for a track on Musixmatch.
    
    Args:
        title: Song title (may include YouTube metadata)
        artist: Artist name (optional, improves accuracy)
        
    Returns:
        Track info dict or None if not found
    """
    api = MusixMatchAPI()
    
    # Clean up the title to remove YouTube artifacts
    cleaned_title = clean_title(title, artist)
    
    # Build search query
    if artist:
        search_query = f"{artist} {cleaned_title}"
    else:
        search_query = cleaned_title
    
    search_query = search_query.strip()
    print(f"Searching Musixmatch for: {search_query}")
    
    try:
        results = api.search_tracks(search_query)
        
        # Handle different response formats
        track_list = None
        
        if isinstance(results, list):
            track_list = results
        elif isinstance(results, dict):
            # Navigate to the track list
            message = results.get("message", {})
            if isinstance(message, dict):
                body = message.get("body", {})
                if isinstance(body, list):
                    track_list = body
                elif isinstance(body, dict):
                    track_list = body.get("track_list", [])
            
            if not track_list:
                body = results.get("body", {})
                if isinstance(body, list):
                    track_list = body
                elif isinstance(body, dict):
                    track_list = body.get("track_list", [])
            
            if not track_list:
                track_list = results.get("track_list", [])
        
        if not track_list:
            print("No tracks found on Musixmatch")
            return None
        
        # Return the first (best) match
        first_item = track_list[0]
        if isinstance(first_item, dict):
            track = first_item.get("track", first_item)
        else:
            print("Unexpected track format")
            return None
            
        track_name = track.get('track_name', 'Unknown')
        artist_name = track.get('artist_name', 'Unknown')
        print(f"Found: {track_name} by {artist_name}")
        return track
        
    except Exception as e:
        print(f"Error searching Musixmatch: {e}")
        import traceback
        traceback.print_exc()
        return None


def get_lyrics(track_id: int) -> str | None:
    """
    Get lyrics for a track by ID.
    
    Args:
        track_id: Musixmatch track ID
        
    Returns:
        Lyrics text or None if not found
    """
    api = MusixMatchAPI()
    
    try:
        result = api.get_track_lyrics(track_id=track_id)
        
        # Handle different response formats
        lyrics_body = None
        
        if isinstance(result, dict):
            # Try nested structure
            lyrics_body = (
                result.get("message", {})
                .get("body", {})
                .get("lyrics", {})
                .get("lyrics_body", "")
            )
            # Or directly in body
            if not lyrics_body:
                lyrics_body = (
                    result.get("body", {})
                    .get("lyrics", {})
                    .get("lyrics_body", "")
                )
            # Or direct lyrics key
            if not lyrics_body:
                lyrics_body = result.get("lyrics", {}).get("lyrics_body", "")
            # Or direct lyrics_body
            if not lyrics_body:
                lyrics_body = result.get("lyrics_body", "")
        elif isinstance(result, str):
            lyrics_body = result
            
        return lyrics_body if lyrics_body else None
        
    except Exception as e:
        print(f"Error fetching lyrics: {e}")
        return None


def get_synced_lyrics(track_id: int) -> list[dict] | None:
    """
    Get time-synced lyrics for a track (if available).
    
    Args:
        track_id: Musixmatch track ID
        
    Returns:
        List of synced lyric dicts with time info, or None
    """
    api = MusixMatchAPI()
    
    try:
        # Try to get rich sync (time-synced) lyrics
        result = api.get_track_richsync(track_id=track_id)
        richsync = (
            result.get("message", {})
            .get("body", {})
            .get("richsync", {})
            .get("richsync_body", "")
        )
        
        if richsync:
            import json
            return json.loads(richsync)
        return None
        
    except Exception as e:
        # Rich sync not available for all tracks
        return None


def fetch_lyrics(title: str, artist: str = "") -> list[LyricLine]:
    """
    Fetch lyrics for a song.
    
    Args:
        title: Song title
        artist: Artist name (optional)
        
    Returns:
        List of LyricLine objects
    """
    # Search for the track
    track = search_track(title, artist)
    if not track:
        return []
    
    track_id = track.get("track_id")
    if not track_id:
        return []
    
    # Try to get synced lyrics first
    synced = get_synced_lyrics(track_id)
    if synced:
        print("Found time-synced lyrics")
        lines = []
        for i, item in enumerate(synced):
            text = item.get("x", "").strip()
            if text:
                lines.append(LyricLine(text=text, line_number=i))
        if lines:
            return lines
    
    # Fall back to regular lyrics
    lyrics_text = get_lyrics(track_id)
    if not lyrics_text:
        print("No lyrics found on Musixmatch")
        return []
    
    # Parse lyrics into lines
    lines = []
    for i, line in enumerate(lyrics_text.split('\n')):
        line = line.strip()
        # Skip Musixmatch watermark
        if "******* This Lyrics is NOT" in line:
            break
        if line:
            lines.append(LyricLine(text=line, line_number=i))
    
    print(f"Fetched {len(lines)} lines of lyrics")
    return lines


if __name__ == "__main__":
    # Test lyrics fetch
    title = input("Enter song title: ")
    artist = input("Enter artist (optional): ")
    
    lines = fetch_lyrics(title, artist)
    for line in lines:
        print(line.text)
