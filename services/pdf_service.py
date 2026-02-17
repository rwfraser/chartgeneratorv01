"""
PDF Service - Create PDFs for lyrics and final chord charts
"""
import os
import re
import sys
from fpdf import FPDF

# Add parent directory to import existing modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from pdf_generator import generate_chord_chart


def create_lyrics_pdf(lyrics_data: dict, song: str, artist: str, job_id: str) -> str:
    """
    Create a PDF with structured lyrics (for sending to Gemini).
    
    Args:
        lyrics_data: Dictionary with 'lines' key containing ChordedLine objects
        song: Song name
        artist: Artist name
        job_id: Unique job identifier
        
    Returns:
        Path to the generated lyrics PDF
    """
    lines = lyrics_data['lines']
    
    # Generate PDF using existing function
    pdf_path = f"temp/{artist} - {song} - Lyrics [{job_id}].pdf"
    
    print(f"  Creating lyrics PDF with {len(lines)} lines")
    
    # Use existing PDF generator (no chords, just lyrics)
    generate_chord_chart(
        title=song,
        artist=artist,
        chorded_lines=lines,
        output_path=pdf_path,
        unique_chords=[]  # No chords in lyrics PDF
    )
    
    print(f"  Lyrics PDF created: {pdf_path}")
    return pdf_path


def clean_gemini_output(text: str) -> str:
    """
    Clean Gemini output by removing citation markers.
    
    Args:
        text: Raw text from Gemini
        
    Returns:
        Cleaned text
    """
    # Remove [cite: N] markers
    cleaned = re.sub(r'\[cite:\s*\d+\]', '', text)
    
    # Remove any markdown code block markers if present
    cleaned = re.sub(r'```[a-z]*\n?', '', cleaned)
    
    # Clean up any extra whitespace but preserve intentional spacing
    lines = cleaned.split('\n')
    cleaned_lines = [line.rstrip() for line in lines]  # Remove trailing spaces
    
    return '\n'.join(cleaned_lines)


def create_final_chord_chart_pdf(chord_chart_text: str, song: str, artist: str, job_id: str) -> str:
    """
    Convert Gemini's text output to a final PDF with monospace font.
    
    Args:
        chord_chart_text: Chord chart text from Gemini
        song: Song name
        artist: Artist name
        job_id: Unique job identifier
        
    Returns:
        Path to the final chord chart PDF
    """
    # Clean the text
    cleaned_text = clean_gemini_output(chord_chart_text)
    
    # Create PDF
    pdf = FPDF()
    pdf.add_page()
    
    # Title
    pdf.set_font('Helvetica', 'B', 16)
    pdf.cell(0, 10, song, ln=True, align='C')
    
    # Artist
    pdf.set_font('Helvetica', 'I', 12)
    pdf.cell(0, 8, artist, ln=True, align='C')
    pdf.ln(5)
    
    # Separator
    pdf.set_draw_color(200, 200, 200)
    pdf.line(20, pdf.get_y(), pdf.w - 20, pdf.get_y())
    pdf.ln(8)
    
    # Chord chart content with MONOSPACE font
    pdf.set_font('Courier', '', 9)  # Courier is monospace
    
    # Split into lines and add to PDF
    for line in cleaned_text.split('\n'):
        # Check if we need a new page
        if pdf.get_y() > pdf.h - 30:
            pdf.add_page()
        
        # Handle section headers (make them bold)
        if line.strip().startswith('[') and line.strip().endswith(']'):
            pdf.set_font('Courier', 'B', 10)
            pdf.cell(0, 5, line, ln=True)
            pdf.set_font('Courier', '', 9)
        else:
            # Regular line
            pdf.cell(0, 5, line, ln=True)
    
    # Save PDF
    pdf_path = f"output/{artist} - {song} - Chord Chart [{job_id}].pdf"
    pdf.output(pdf_path)
    
    print(f"  Final chord chart PDF created: {pdf_path}")
    return pdf_path


if __name__ == "__main__":
    # Test clean_gemini_output
    test_text = """[Intro]
Em7   G   Dsus4   A7sus4  (x4)


[Verse 1]
Em7                 G
Today is gonna be the day [cite: 3]
               Dsus4                      A7sus4
That they're gonna throw it back to you [cite: 4]"""
    
    cleaned = clean_gemini_output(test_text)
    print("Cleaned output:")
    print(cleaned)
    print("\n✓ Citation markers removed")
