"""
Chord Chart Generator - Main Entry Point

Generate guitar chord charts with lyrics from YouTube videos.
"""
import argparse
import os
import sys
from pathlib import Path

from config import Config
from downloader import download_audio, get_video_info, sanitize_filename
from lyrics_fetcher import fetch_lyrics
from pdf_generator import generate_chord_chart
from merger import ChordedLine  # For creating lyrics-only lines


def create_output_dirs():
    """Create necessary output directories."""
    Path(Config.DEFAULT_OUTPUT_DIR).mkdir(parents=True, exist_ok=True)
    Path(Config.TEMP_AUDIO_DIR).mkdir(parents=True, exist_ok=True)


def detect_song_structure(lyrics: list) -> list[ChordedLine]:
    """
    Detect song structure (verse, chorus, bridge) and add spacing.
    
    Args:
        lyrics: List of LyricLine objects
        
    Returns:
        List of ChordedLine objects with section breaks
    """
    section_markers = [
        '[verse', '[chorus', '[bridge', '[intro', '[outro',
        '[pre-chorus', '[hook', '[refrain', '[interlude',
        '(verse', '(chorus', '(bridge', '(intro', '(outro'
    ]
    
    chorded_lines = []
    prev_line_was_empty = False
    seen_lyrics = {}  # Track repeated sections (chorus detection)
    
    for i, lyric in enumerate(lyrics):
        text = lyric.text.strip()
        text_lower = text.lower()
        
        # Check if this is a section marker
        is_section_marker = any(marker in text_lower for marker in section_markers)
        
        # Check if this is a repeated section (likely chorus)
        is_repeated = text in seen_lyrics and len(text) > 20
        if text and not is_section_marker:
            if text not in seen_lyrics:
                seen_lyrics[text] = i
        
        # Add extra blank line before section markers or repeated sections
        if (is_section_marker or is_repeated) and i > 0 and not prev_line_was_empty:
            chorded_lines.append(ChordedLine(lyrics="", chords=[]))
        
        # Add the lyric line
        chorded_lines.append(ChordedLine(lyrics=text, chords=[]))
        
        # Track empty lines
        prev_line_was_empty = (text == "")
        
        # Add extra blank line after section markers
        if is_section_marker and i < len(lyrics) - 1:
            chorded_lines.append(ChordedLine(lyrics="", chords=[]))
    
    return chorded_lines


def process_youtube_video(
    url: str,
    output_dir: str | None = None,
    keep_audio: bool = False
) -> str:
    """
    Process a YouTube video and generate a chord chart PDF.
    
    Args:
        url: YouTube video URL
        output_dir: Optional output directory (uses default if not specified)
        keep_audio: Whether to keep the downloaded audio file
        
    Returns:
        Path to the generated PDF
    """
    create_output_dirs()
    output_dir = output_dir or Config.DEFAULT_OUTPUT_DIR
    
    print("=" * 60)
    print("LYRICS PDF GENERATOR")
    print("=" * 60)
    
    # Step 1: Download audio
    print("\n[1/4] Downloading audio from YouTube...")
    audio_path, video_info = download_audio(url, Config.TEMP_AUDIO_DIR)
    
    title = video_info['title']
    artist = video_info['artist']
    
    print(f"      Title: {title}")
    print(f"      Artist: {artist}")
    
    song_duration = video_info.get('duration', 0)
    
    try:
        # Step 2: Fetch lyrics from Musixmatch
        print("\n[2/4] Fetching lyrics from Musixmatch...")
        lyrics = fetch_lyrics(title, artist)
        if not lyrics:
            print("      WARNING: No lyrics found, generating chord-only chart")
        else:
            print(f"      Found {len(lyrics)} lines of lyrics")
        
        # Step 3: Generate PDF (lyrics only)
        print("\n[3/3] Generating PDF...")
        
        # Convert lyrics to ChordedLine format with section detection
        chorded_lines = detect_song_structure(lyrics)
        
        safe_title = sanitize_filename(title)
        pdf_path = os.path.join(output_dir, f"{safe_title} - Lyrics.pdf")
        
        generate_chord_chart(
            title=title,
            artist=artist,
            chorded_lines=chorded_lines,
            output_path=pdf_path,
            unique_chords=[]  # No chords
        )
        
        print("\n" + "=" * 60)
        print("SUCCESS!")
        print(f"Lyrics PDF saved to: {pdf_path}")
        print("=" * 60)
        
        return pdf_path
        
    finally:
        # Cleanup temp audio file
        if not keep_audio and os.path.exists(audio_path):
            os.remove(audio_path)
            print(f"\nCleaned up temporary audio file")


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        description="Generate lyrics PDFs from YouTube videos.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
  python main.py "https://youtu.be/abc123" --output ./my_lyrics
  python main.py "https://youtube.com/watch?v=xyz" --keep-audio

Lyrics are fetched from Musixmatch (no API key required).
Audio is downloaded but not processed for chords.
        """
    )
    
    parser.add_argument(
        "url",
        help="YouTube video URL"
    )
    
    parser.add_argument(
        "-o", "--output",
        help="Output directory for the PDF",
        default=None
    )
    
    parser.add_argument(
        "--keep-audio",
        action="store_true",
        help="Keep the downloaded audio file"
    )
    
    args = parser.parse_args()
    
    # Process the video
    try:
        pdf_path = process_youtube_video(
            url=args.url,
            output_dir=args.output,
            keep_audio=args.keep_audio
        )
    except KeyboardInterrupt:
        print("\n\nOperation cancelled by user.")
        sys.exit(1)
    except Exception as e:
        print(f"\nError: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
