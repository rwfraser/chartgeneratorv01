"""
YouTube Service - Search and download audio from YouTube
"""
import os
import yt_dlp
from pathlib import Path


def search_and_download_youtube(song: str, artist: str, job_id: str) -> str:
    """
    Search YouTube for a song and download the audio as MP3.
    
    Args:
        song: Song name
        artist: Artist name
        job_id: Unique job identifier
        
    Returns:
        Path to the downloaded MP3 file
    """
    # Create search query
    query = f"{artist} {song}"
    search_query = f"ytsearch1:{query}"  # ytsearch1 gets first result
    
    # Output path
    output_template = f"temp/{artist} - {song} [{job_id}].%(ext)s"
    
    # yt-dlp options
    ydl_opts = {
        'format': 'bestaudio/best',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'outtmpl': output_template,
        'quiet': True,
        'no_warnings': True,
    }
    
    print(f"  Searching YouTube: {query}")
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        # Search and download
        info = ydl.extract_info(search_query, download=True)
        
        # Get the video title for confirmation
        if 'entries' in info:
            video = info['entries'][0]
            video_title = video.get('title', 'Unknown')
            print(f"  Found: {video_title}")
    
    # Construct the expected output path
    mp3_path = f"temp/{artist} - {song} [{job_id}].mp3"
    
    if not os.path.exists(mp3_path):
        raise FileNotFoundError(f"Downloaded file not found: {mp3_path}")
    
    print(f"  Audio saved: {mp3_path}")
    return mp3_path


if __name__ == "__main__":
    # Test
    import sys
    if len(sys.argv) >= 3:
        song = sys.argv[1]
        artist = sys.argv[2]
        mp3 = search_and_download_youtube(song, artist, "test")
        print(f"\nSuccess! Downloaded to: {mp3}")
    else:
        print("Usage: python youtube_service.py 'song name' 'artist name'")
