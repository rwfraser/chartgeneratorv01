"""
Configuration management for settings.
"""
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    # Output settings
    DEFAULT_OUTPUT_DIR = os.getenv("OUTPUT_DIR", "./output")
    
    # Audio settings
    TEMP_AUDIO_DIR = os.getenv("TEMP_DIR", "./temp")
    
    # PDF settings
    PDF_FONT_SIZE = 11
    PDF_CHORD_FONT_SIZE = 10
    PDF_TITLE_FONT_SIZE = 16
    PDF_MARGIN = 20
