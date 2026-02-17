"""
PDF chord chart generator using fpdf2.
"""
from pathlib import Path
from fpdf import FPDF
from merger import ChordedLine
from config import Config


class ChordChartPDF(FPDF):
    """Custom PDF class for chord charts."""
    
    def __init__(self, title: str, artist: str):
        super().__init__()
        self.title_text = title
        self.artist_text = artist
        
    def header(self):
        """Add header to each page."""
        if self.page_no() > 1:
            self.set_font('Helvetica', 'I', 8)
            self.cell(0, 5, f"{self.title_text} - {self.artist_text}", align='C')
            self.ln(10)
    
    def footer(self):
        """Add footer with page number."""
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.cell(0, 10, f'Page {self.page_no()}', align='C')


def generate_chord_chart(
    title: str,
    artist: str,
    chorded_lines: list[ChordedLine],
    output_path: str,
    unique_chords: list[str] | None = None
) -> str:
    """
    Generate a PDF chord chart.
    
    Args:
        title: Song title
        artist: Artist name
        chorded_lines: Lines with lyrics and chord positions
        output_path: Path to save the PDF
        unique_chords: Optional list of unique chords used (for summary)
        
    Returns:
        Path to the generated PDF
    """
    # Ensure output directory exists
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    pdf = ChordChartPDF(title, artist)
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()
    
    # Title
    pdf.set_font('Helvetica', 'B', Config.PDF_TITLE_FONT_SIZE)
    pdf.cell(0, 10, title, ln=True, align='C')
    
    # Artist
    pdf.set_font('Helvetica', 'I', 12)
    pdf.cell(0, 8, artist, ln=True, align='C')
    pdf.ln(5)
    
    # Chord summary (if provided)
    if unique_chords:
        pdf.set_font('Helvetica', 'B', 10)
        pdf.cell(0, 6, "Chords used: " + "  ".join(unique_chords), ln=True)
        pdf.ln(5)
    
    # Separator line
    pdf.set_draw_color(200, 200, 200)
    pdf.line(Config.PDF_MARGIN, pdf.get_y(), 
             pdf.w - Config.PDF_MARGIN, pdf.get_y())
    pdf.ln(8)
    
    # Lyrics with chords
    # Using Courier for monospace alignment
    for line in chorded_lines:
        # Check if we need a new page
        if pdf.get_y() > pdf.h - 40:
            pdf.add_page()
        
        chord_line = line.get_chord_line()
        
        # Always print chord line (blank if no chords, for spacing)
        pdf.set_font('Courier', 'B', Config.PDF_CHORD_FONT_SIZE)
        pdf.set_text_color(0, 100, 180)  # Blue for chords
        pdf.cell(0, 5, chord_line if chord_line.strip() else " ", ln=True)
        
        # Print lyrics line
        pdf.set_font('Courier', '', Config.PDF_FONT_SIZE)
        pdf.set_text_color(0, 0, 0)  # Black for lyrics
        
        # Handle empty lines (verse breaks)
        if not line.lyrics.strip():
            pdf.ln(8)
        else:
            pdf.cell(0, 5, line.lyrics, ln=True)
            pdf.ln(2)
    
    # Save PDF
    pdf.output(output_path)
    print(f"PDF saved to: {output_path}")
    return output_path


def generate_simple_chart(
    title: str,
    artist: str,
    lyrics_with_chords: list[tuple[str, str]],  # (chord_line, lyric_line)
    output_path: str
) -> str:
    """
    Generate a simple PDF from pre-formatted chord/lyric pairs.
    Useful when importing from external sources.
    """
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    
    pdf = ChordChartPDF(title, artist)
    pdf.set_auto_page_break(auto=True, margin=20)
    pdf.add_page()
    
    # Title
    pdf.set_font('Helvetica', 'B', Config.PDF_TITLE_FONT_SIZE)
    pdf.cell(0, 10, title, ln=True, align='C')
    
    # Artist
    pdf.set_font('Helvetica', 'I', 12)
    pdf.cell(0, 8, artist, ln=True, align='C')
    pdf.ln(10)
    
    for chord_line, lyric_line in lyrics_with_chords:
        if pdf.get_y() > pdf.h - 40:
            pdf.add_page()
        
        if chord_line.strip():
            pdf.set_font('Courier', 'B', Config.PDF_CHORD_FONT_SIZE)
            pdf.set_text_color(0, 100, 180)
            pdf.cell(0, 5, chord_line, ln=True)
        
        pdf.set_font('Courier', '', Config.PDF_FONT_SIZE)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 5, lyric_line, ln=True)
        pdf.ln(3)
    
    pdf.output(output_path)
    return output_path


if __name__ == "__main__":
    # Test with sample data
    from merger import ChordedLine
    
    sample_lines = [
        ChordedLine("Hello, is it me you're looking for?", [(0, "Am"), (20, "G")]),
        ChordedLine("I can see it in your eyes", [(0, "F"), (15, "C")]),
        ChordedLine("I can see it in your smile", [(0, "Am"), (15, "G")]),
    ]
    
    generate_chord_chart(
        title="Hello",
        artist="Lionel Richie",
        chorded_lines=sample_lines,
        output_path="./test_output.pdf",
        unique_chords=["Am", "G", "F", "C"]
    )
