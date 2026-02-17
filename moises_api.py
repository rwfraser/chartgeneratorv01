"""
Moises API integration for chord, beat, and lyric detection.
Requires audio file to be uploaded to S3 or accessible via URL.
"""
import os
import time
import json
import boto3
from dataclasses import dataclass
from typing import Optional
import requests
from dotenv import load_dotenv

load_dotenv()


@dataclass
class MoisesChord:
    """A chord detected by Moises API."""
    name: str
    time: float  # seconds


@dataclass
class MoisesBeat:
    """A beat detected by Moises API."""
    time: float  # seconds


@dataclass
class MoisesLyric:
    """A lyric line with timing from Moises API."""
    text: str
    start_time: float  # seconds
    end_time: float  # seconds


@dataclass
class MoisesResult:
    """Complete result from Moises API analysis."""
    chords: list[MoisesChord]
    beats: list[MoisesBeat]
    lyrics: list[MoisesLyric]
    bpm: Optional[float] = None


class S3Uploader:
    """Upload audio files to S3 for Moises API."""
    
    def __init__(self):
        """Initialize S3 client."""
        self.s3_client = boto3.client('s3')
        self.bucket_name = os.getenv('AWS_S3_BUCKET', 'moises-audio-uploads')
        self.region = os.getenv('AWS_REGION', 'us-east-1')
    
    def upload_file(self, file_path: str, key: Optional[str] = None) -> str:
        """
        Upload file to S3 and return public URL.
        
        Args:
            file_path: Path to audio file
            key: Optional S3 key (defaults to filename)
            
        Returns:
            Public URL to the uploaded file
        """
        if key is None:
            import os.path
            key = f"temp/{os.path.basename(file_path)}"
        
        # Upload file
        self.s3_client.upload_file(
            file_path,
            self.bucket_name,
            key,
            ExtraArgs={'ACL': 'public-read'}
        )
        
        # Generate public URL
        url = f"https://{self.bucket_name}.s3.{self.region}.amazonaws.com/{key}"
        return url
    
    def delete_file(self, key: str):
        """Delete file from S3."""
        self.s3_client.delete_object(Bucket=self.bucket_name, Key=key)


class MoisesAPI:
    """Client for Moises API chord, beat, and lyric detection."""
    
    BASE_URL = "https://developer.moises.ai/api"
    
    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Moises API client.
        
        Args:
            api_key: Moises API key (or set MOISES_API_KEY env var)
        """
        self.api_key = api_key or os.getenv("MOISES_API_KEY")
        if not self.api_key:
            raise ValueError(
                "Moises API key required. Set MOISES_API_KEY environment variable "
                "or pass api_key parameter"
            )
        
        self.headers = {
            "Authorization": self.api_key,
            "Content-Type": "application/json"
        }
        
        # Initialize S3 uploader
        try:
            self.s3_uploader = S3Uploader()
        except Exception as e:
            print(f"Warning: S3 uploader not available: {e}")
            self.s3_uploader = None
    
    def upload_audio(self, audio_path: str) -> str:
        """
        Upload audio file to S3 and return URL.
        
        Args:
            audio_path: Path to audio file
            
        Returns:
            Public URL to audio file
        """
        if not self.s3_uploader:
            raise RuntimeError(
                "S3 uploader not configured. Set AWS credentials and AWS_S3_BUCKET."
            )
        
        print(f"Uploading {audio_path} to S3...")
        url = self.s3_uploader.upload_file(audio_path)
        print(f"Uploaded to: {url}")
        return url
    
    def create_job(self, audio_url: str) -> str:
        """
        Create a Moises analysis job.
        
        Args:
            audio_url: Public URL of the audio file
            
        Returns:
            Job ID
        """
        payload = {
            "inputUrl": audio_url,
            "operations": [
                {
                    "type": "BEATS_CHORDS"
                }
            ]
        }
        
        print(f"Creating Moises job...")
        
        response = requests.post(
            f"{self.BASE_URL}/media",
            headers=self.headers,
            json=payload
        )
        
        if response.status_code != 200:
            print(f"API Response Status: {response.status_code}")
            print(f"API Response: {response.text}")
        
        response.raise_for_status()
        data = response.json()
        
        job_id = data.get("id")
        print(f"Job created: {job_id}")
        return job_id
    
    def get_job_status(self, job_id: str) -> dict:
        """
        Check job status.
        
        Args:
            job_id: Job ID
            
        Returns:
            Job status dict
        """
        response = requests.get(
            f"{self.BASE_URL}/media/{job_id}",
            headers=self.headers
        )
        response.raise_for_status()
        return response.json()
    
    def wait_for_job(self, job_id: str, max_wait: int = 300, poll_interval: int = 5) -> dict:
        """
        Wait for job to complete.
        
        Args:
            job_id: Job ID
            max_wait: Maximum time to wait in seconds
            poll_interval: How often to check status in seconds
            
        Returns:
            Completed job data
        """
        elapsed = 0
        while elapsed < max_wait:
            status_data = self.get_job_status(job_id)
            status = status_data.get("status")
            
            print(f"  Status: {status} (elapsed: {elapsed}s)")
            
            if status == "SUCCEEDED":
                return status_data
            elif status == "FAILED":
                error = status_data.get("result", {}).get("error", 'Unknown error')
                raise Exception(f"Moises job failed: {error}")
            
            time.sleep(poll_interval)
            elapsed += poll_interval
        
        raise TimeoutError(f"Job did not complete within {max_wait} seconds")
    
    def parse_result(self, job_data: dict) -> MoisesResult:
        """
        Parse complete result from Moises API.
        
        Args:
            job_data: Completed job data
            
        Returns:
            MoisesResult with chords, beats, and lyrics
        """
        result = job_data.get("result", {})
        operations = result.get("operations", [])
        
        chords = []
        beats = []
        lyrics = []
        bpm = None
        
        # Find BEATS_CHORDS operation
        for op in operations:
            if op.get("type") == "BEATS_CHORDS":
                op_result = op.get("result", {})
                
                # Extract chords
                chords_data = op_result.get("chords", [])
                for chord_info in chords_data:
                    name = chord_info.get("name", "")
                    time = chord_info.get("time", 0)
                    if name and name != "N":  # Skip "N" (no chord)
                        chords.append(MoisesChord(name=name, time=time))
                
                # Extract beats
                beats_data = op_result.get("beats", [])
                for beat_info in beats_data:
                    time = beat_info.get("time", 0)
                    beats.append(MoisesBeat(time=time))
                
                # Extract BPM
                bpm = op_result.get("bpm")
                
                # Extract lyrics if available
                lyrics_data = op_result.get("lyrics", [])
                for lyric_info in lyrics_data:
                    text = lyric_info.get("text", "")
                    start = lyric_info.get("startTime", 0)
                    end = lyric_info.get("endTime", start)
                    if text.strip():
                        lyrics.append(MoisesLyric(
                            text=text,
                            start_time=start,
                            end_time=end
                        ))
        
        return MoisesResult(
            chords=chords,
            beats=beats,
            lyrics=lyrics,
            bpm=bpm
        )
    
    def analyze_audio(self, audio_path: str, audio_url: Optional[str] = None) -> MoisesResult:
        """
        Analyze audio file and get chords, beats, and lyrics.
        
        Args:
            audio_path: Path to audio file (for upload if url not provided)
            audio_url: Optional public URL to audio (if already uploaded)
            
        Returns:
            MoisesResult with complete analysis
        """
        # Upload audio if URL not provided
        if not audio_url:
            audio_url = self.upload_audio(audio_path)
        
        # Create analysis job
        job_id = self.create_job(audio_url)
        
        # Wait for completion
        print("Waiting for Moises analysis...")
        job_data = self.wait_for_job(job_id)
        
        # Parse results
        print("Parsing results...")
        result = self.parse_result(job_data)
        
        print(f"✓ Found {len(result.chords)} chords")
        print(f"✓ Found {len(result.beats)} beats")
        if result.bpm:
            print(f"✓ BPM: {result.bpm}")
        if result.lyrics:
            print(f"✓ Found {len(result.lyrics)} lyric segments")
        
        return result


def analyze_with_moises(audio_path: str, api_key: Optional[str] = None) -> MoisesResult:
    """
    Convenience function to analyze audio with Moises API.
    
    Args:
        audio_path: Path to audio file
        api_key: Optional API key (uses env var if not provided)
        
    Returns:
        MoisesResult with chords, beats, and lyrics
    """
    api = MoisesAPI(api_key=api_key)
    return api.analyze_audio(audio_path)


if __name__ == "__main__":
    # Test the API
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python moises_api.py <audio_file>")
        sys.exit(1)
    
    audio_file = sys.argv[1]
    
    try:
        result = analyze_with_moises(audio_file)
        
        print(f"\n{'='*60}")
        print("ANALYSIS COMPLETE")
        print(f"{'='*60}")
        
        if result.bpm:
            print(f"\nBPM: {result.bpm}")
        
        print(f"\nChords ({len(result.chords)}):")
        for i, chord in enumerate(result.chords[:20]):  # Show first 20
            print(f"  {i+1}. [{chord.time:.1f}s] {chord.name}")
        
        if result.lyrics:
            print(f"\nLyrics ({len(result.lyrics)} segments):")
            for lyric in result.lyrics[:10]:  # Show first 10
                print(f"  [{lyric.start_time:.1f}s] {lyric.text}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
