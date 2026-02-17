"""
YouTube audio downloader using yt-dlp.
"""
import os
import re
from pathlib import Path
import yt_dlp


def sanitize_filename(title: str) -> str:
    """Remove invalid characters from filename."""
    return re.sub(r'[<>:"/\\|?*]', '', title)[:100]


def get_video_info(url: str) -> dict:
    """Extract video metadata without downloading."""
    ydl_opts = {
        'quiet': True,
        'no_warnings': True,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
        return {
            'title': info.get('title', 'Unknown'),
            'artist': info.get('artist') or info.get('uploader', 'Unknown'),
            'duration': info.get('duration', 0),
        }


def download_audio(url: str, output_dir: str = "./temp") -> tuple[str, dict]:
    """
    Download audio from YouTube video.
    
    Args:
        url: YouTube video URL
        output_dir: Directory to save the audio file
        
    Returns:
        Tuple of (audio_file_path, video_info)
    """
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    
    # First get video info
    video_info = get_video_info(url)
    safe_title = sanitize_filename(video_info['title'])
    output_path = os.path.join(output_dir, f"{safe_title}.mp3")
    
    ydl_opts = {
        'format': 'bestaudio/best',
        'postprocessors': [{
            'key': 'FFmpegExtractAudio',
            'preferredcodec': 'mp3',
            'preferredquality': '192',
        }],
        'outtmpl': os.path.join(output_dir, f"{safe_title}.%(ext)s"),
        'quiet': False,
        'no_warnings': False,
    }
    
    print(f"Downloading: {video_info['title']}")
    
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    
    print(f"Audio saved to: {output_path}")
    return output_path, video_info


if __name__ == "__main__":
    # Test download
    test_url = input("Enter YouTube URL: ")
    audio_path, info = download_audio(test_url)
    print(f"Downloaded: {info['title']} by {info['artist']}")
