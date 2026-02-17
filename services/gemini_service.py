"""
Gemini Service - Use Google Gemini AI for chord detection
"""
import os
try:
    from google import genai
except ImportError:
    import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()


def generate_chord_chart_with_gemini(mp3_path: str, lyrics_pdf_path: str) -> str:
    """
    Send audio and lyrics to Gemini AI to generate a chord chart.
    
    Args:
        mp3_path: Path to the MP3 audio file
        lyrics_pdf_path: Path to the lyrics PDF file
        
    Returns:
        Chord chart as text (with chords positioned above lyrics)
    """
    # Configure Gemini
    api_key = os.getenv('GEMINI_API_KEY')
    if not api_key:
        raise ValueError("GEMINI_API_KEY not found in environment variables")
    
    genai.configure(api_key=api_key)
    
    print(f"  Uploading files to Gemini...")
    
    # Upload both files to Gemini
    audio_file = genai.upload_file(mp3_path)
    lyrics_file = genai.upload_file(lyrics_pdf_path)
    
    print(f"  Files uploaded: {audio_file.name}, {lyrics_file.name}")
    print(f"  Generating chord chart with Gemini 3 Pro...")
    
    # Create the prompt
    prompt = """Attached is a song in .mp3 format and lyrics reference in .pdf format.

Please analyze the song and create a complete guitar chord chart with lyrics.

Requirements:
1. Listen to the audio to identify the correct chords and transcribe the lyrics accurately
2. If the PDF contains placeholder text, extract the complete lyrics from the audio
3. Place chord symbols above the lyrics where chord changes occur
4. Use proper spacing for alignment (this will be rendered in a monospace font)
5. Include section markers like [Intro], [Verse 1], [Chorus], [Bridge], etc.
6. Group chords on their own line when appropriate (e.g., "Em7  G  Dsus4  A7sus4")
7. Format the output as plain text optimized for monospace font display

Output format example:
[Intro]
Em7   G   Dsus4   A7sus4

[Verse 1]
Em7                 G
Today is gonna be the day
               Dsus4                      A7sus4
That they're gonna throw it back to you

[Chorus]
    C           D              Em7
Because maybe, you're gonna be the one that saves me
    C     D           Em7
And after all, you're my wonderwall

Please provide the complete chord chart with all lyrics now."""

    # Use Gemini 3 Pro Preview model
    model = genai.GenerativeModel('gemini-3-pro-preview')
    
    # Generate content
    response = model.generate_content([
        prompt,
        audio_file,
        lyrics_file
    ])
    
    print(f"  Gemini response received ({len(response.text)} characters)")
    
    # Return the chord chart text
    return response.text


if __name__ == "__main__":
    # Test
    import sys
    if len(sys.argv) >= 3:
        mp3 = sys.argv[1]
        pdf = sys.argv[2]
        
        print(f"Testing Gemini service...")
        print(f"MP3: {mp3}")
        print(f"PDF: {pdf}")
        
        chart = generate_chord_chart_with_gemini(mp3, pdf)
        
        print("\n" + "="*60)
        print("CHORD CHART GENERATED:")
        print("="*60)
        print(chart[:500])  # Show first 500 chars
        print("\n... (truncated)")
    else:
        print("Usage: python gemini_service.py <mp3_file> <pdf_file>")
