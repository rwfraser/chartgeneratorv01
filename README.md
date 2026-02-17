# Lyrics PDF Generator

Generate professional lyrics PDFs from YouTube videos.

## Features

- 🎵 Downloads audio from YouTube videos
- 📝 Fetches lyrics from Musixmatch (no API key required)
- 📄 Generates clean, formatted PDF with song lyrics
- 🎧 Keeps MP3 audio file (optional)
- ⚡ Simple and fast - no complex dependencies

## Requirements

- Python 3.10+
- FFmpeg (required for audio processing)

## Installation

### 1. Install FFmpeg

**Windows (using Chocolatey):**
```powershell
choco install ffmpeg
```

**Windows (manual):**
Download from https://ffmpeg.org/download.html and add to PATH.

### 2. Set up the project

```powershell
cd C:\Users\RogerIdaho\Projects\chord-chart-generator

# Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dependencies
pip install -r requirements.txt
```

## Usage

### Basic usage

```powershell
python main.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

### With options

```powershell
# Specify output directory
python main.py "https://youtu.be/abc123" --output ./my_charts

# Keep the downloaded audio file
python main.py "https://youtube.com/watch?v=xyz" --keep-audio
```

### Output

The tool generates a PDF file in the `./output` directory (or your specified directory) with:
- Song title and artist
- Clean, formatted lyrics

## Project Structure

```
chord-chart-generator/
├── main.py              # CLI entry point
├── config.py            # Configuration management
├── downloader.py        # YouTube audio download
├── lyrics_fetcher.py    # Musixmatch lyrics fetching
├── chord_detector.py    # Audio chord detection
├── merger.py            # Merge chords with lyrics
├── pdf_generator.py     # PDF generation
├── requirements.txt     # Python dependencies
└── README.md
```

## Limitations

- **Lyrics availability**: Lyrics are fetched from Musixmatch. Some songs may not have lyrics available.
- **Copyright**: Be mindful of copyright when using generated lyrics PDFs.

## Troubleshooting

### "FFmpeg not found"
Make sure FFmpeg is installed and in your system PATH.

### "No lyrics found"
The song may not be in the Musixmatch database. The tool will still generate a chord chart without lyrics.

### Chord detection seems inaccurate
Chord detection uses chromagram analysis which works best for simple pop/rock songs with clear chord progressions. Complex arrangements may produce less accurate results.

## License

MIT License - Use freely for personal and educational purposes.
