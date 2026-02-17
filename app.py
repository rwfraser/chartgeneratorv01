"""
Chord Chart Generator Web Application
Flask backend for generating guitar chord charts using Gemini AI
"""
import os
import uuid
from flask import Flask, render_template, request, jsonify, send_file
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Import services
from services.youtube_service import search_and_download_youtube
from services.improved_lyrics_chords_service import (
    fetch_and_structure_lyrics,
    get_chord_chart_text_from_ug
)
from services.pdf_service import create_lyrics_pdf, create_final_chord_chart_pdf
from services.gemini_service import generate_chord_chart_with_gemini

app = Flask(__name__)

# Configuration
app.config['TEMP_FOLDER'] = Path('temp')
app.config['OUTPUT_FOLDER'] = Path('output')
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024  # 50MB max

# Ensure directories exist
app.config['TEMP_FOLDER'].mkdir(exist_ok=True)
app.config['OUTPUT_FOLDER'].mkdir(exist_ok=True)


@app.route('/')
def index():
    """Render the main page"""
    return render_template('index.html')


@app.route('/api/generate', methods=['POST'])
def generate_chord_chart():
    """
    Main endpoint to generate chord chart.
    
    Request JSON:
    {
        "song": "song name",
        "artist": "artist name",
        "keep_files": true/false
    }
    
    Returns:
    {
        "success": true,
        "pdf_url": "/api/download/{job_id}",
        "job_id": "uuid"
    }
    """
    try:
        data = request.get_json()
        song = data.get('song', '').strip()
        artist = data.get('artist', '').strip()
        keep_files = data.get('keep_files', False)
        
        if not song or not artist:
            return jsonify({
                'success': False,
                'error': 'Song and artist names are required'
            }), 400
        
        # Generate unique job ID
        job_id = str(uuid.uuid4())[:8]
        
        # Step 1: Search and download YouTube audio
        print(f"[{job_id}] Searching YouTube for: {artist} - {song}")
        mp3_path = search_and_download_youtube(song, artist, job_id)
        
        # Step 2: Fetch and structure lyrics
        print(f"[{job_id}] Fetching lyrics from Musixmatch")
        lyrics_data = fetch_and_structure_lyrics(song, artist)
        
        # Step 3: Create lyrics PDF
        print(f"[{job_id}] Creating lyrics PDF")
        lyrics_pdf_path = create_lyrics_pdf(
            lyrics_data,
            song,
            artist,
            job_id
        )
        
        # Step 4: Try Ultimate Guitar for chords (fast, high quality, free)
        print(f"[{job_id}] Trying Ultimate Guitar for chords...")
        chord_chart_text = get_chord_chart_text_from_ug(song, artist)
        
        # Step 4b: Fall back to Gemini if Ultimate Guitar doesn't have it
        if not chord_chart_text:
            print(f"[{job_id}] Ultimate Guitar didn't have it, using Gemini AI (may take longer)...")
            chord_chart_text = generate_chord_chart_with_gemini(
                mp3_path,
                lyrics_pdf_path
            )
        else:
            print(f"[{job_id}] Got high-quality chord chart from Ultimate Guitar!")
        
        # Step 5: Create final chord chart PDF
        print(f"[{job_id}] Creating final chord chart PDF")
        final_pdf_path = create_final_chord_chart_pdf(
            chord_chart_text,
            song,
            artist,
            job_id
        )
        
        # Step 6: Cleanup intermediate files if requested
        if not keep_files:
            try:
                os.remove(mp3_path)
                os.remove(lyrics_pdf_path)
                print(f"[{job_id}] Cleaned up intermediate files")
            except Exception as e:
                print(f"[{job_id}] Cleanup warning: {e}")
        
        return jsonify({
            'success': True,
            'pdf_url': f'/api/download/{job_id}',
            'job_id': job_id
        })
        
    except Exception as e:
        print(f"Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/download/<job_id>')
def download_chord_chart(job_id):
    """Download the generated chord chart PDF"""
    try:
        # Find the PDF file
        pdf_files = list(app.config['OUTPUT_FOLDER'].glob(f'*{job_id}*.pdf'))
        
        if not pdf_files:
            return jsonify({
                'success': False,
                'error': 'PDF not found'
            }), 404
        
        return send_file(
            pdf_files[0],
            as_attachment=True,
            download_name=pdf_files[0].name
        )
        
    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({
        'status': 'healthy',
        'service': 'Chord Chart Generator'
    })


if __name__ == '__main__':
    # Check for required environment variables
    required_vars = ['GEMINI_API_KEY']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        print(f"ERROR: Missing required environment variables: {', '.join(missing_vars)}")
        print("Please set them in your .env file")
        exit(1)
    
    print("="*60)
    print("Chord Chart Generator - Web Application")
    print("="*60)
    print(f"Temp folder: {app.config['TEMP_FOLDER'].absolute()}")
    print(f"Output folder: {app.config['OUTPUT_FOLDER'].absolute()}")
    print("="*60)
    
    app.run(debug=True, host='127.0.0.1', port=5000)
