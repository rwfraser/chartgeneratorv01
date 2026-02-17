# Moises API Setup Guide

This guide explains how to set up the Moises API integration for accurate chord detection.

## Overview

The Moises API provides professional-grade:
- **Chord detection** - Accurate chord recognition with timing
- **Beat detection** - BPM and beat timing
- **Lyric transcription** - Auto-transcribed lyrics with timing (optional)

## Requirements

1. **Moises API Key** - Get credits at https://developer.moises.ai/
2. **AWS S3 Bucket** - For uploading audio files (Moises needs a public URL)
3. **AWS Credentials** - Configured locally

## Step 1: Get Moises API Key

1. Sign up at https://developer.moises.ai/
2. Purchase credits (pay-as-you-go pricing)
3. Create an API key in your dashboard
4. Add to `.env`:
   ```
   MOISES_API_KEY=your-api-key-here
   ```

## Step 2: Set Up AWS S3

### Create S3 Bucket

```bash
# Using AWS CLI
aws s3 mb s3://moises-audio-uploads --region us-east-1

# Make bucket public-readable (for Moises to access the files)
aws s3api put-bucket-policy --bucket moises-audio-uploads --policy '{
  "Version": "2012-10-17",
  "Statement": [{
    "Sid": "PublicReadGetObject",
    "Effect": "Allow",
    "Principal": "*",
    "Action": "s3:GetObject",
    "Resource": "arn:aws:s3:::moises-audio-uploads/*"
  }]
}'
```

### Configure AWS Credentials

Option A: AWS CLI (recommended)
```bash
aws configure
# Enter your AWS Access Key ID
# Enter your AWS Secret Access Key  
# Enter region: us-east-1
```

Option B: Environment Variables
```bash
export AWS_ACCESS_KEY_ID=your-access-key
export AWS_SECRET_ACCESS_KEY=your-secret-key
export AWS_REGION=us-east-1
```

Option C: `.env` file (not recommended for security)
```
AWS_ACCESS_KEY_ID=your-access-key
AWS_SECRET_ACCESS_KEY=your-secret-key
```

### Update `.env`

```
AWS_S3_BUCKET=moises-audio-uploads
AWS_REGION=us-east-1
```

## Step 3: Install Dependencies

```bash
pip install boto3
# or
pip install -r requirements.txt
```

## Step 4: Test

```bash
python main.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

The tool will:
1. Download audio from YouTube
2. Upload audio to S3
3. Send S3 URL to Moises API
4. Wait for analysis (30-60 seconds)
5. Generate PDF with accurate chords and lyrics

## How It Works

```
┌─────────────┐
│   YouTube   │
│   Download  │
└──────┬──────┘
       │
       ▼
┌─────────────┐
│  Upload to  │
│     S3      │
└──────┬──────┘
       │ (public URL)
       ▼
┌─────────────┐
│   Moises    │
│     API     │
└──────┬──────┘
       │ (JSON response)
       ▼
┌─────────────┐
│  Parse &    │
│  Generate   │
│     PDF     │
└─────────────┘
```

## Moises API Response Structure

```json
{
  "id": "job-id",
  "status": "SUCCEEDED",
  "result": {
    "operations": [
      {
        "type": "BEATS_CHORDS",
        "result": {
          "chords": [
            {"name": "Em7", "time": 0.5},
            {"name": "G", "time": 2.1},
            ...
          ],
          "beats": [
            {"time": 0.0},
            {"time": 0.5},
            ...
          ],
          "bpm": 87.5,
          "lyrics": [
            {
              "text": "Today is gonna be the day",
              "startTime": 18.5,
              "endTime": 20.2
            },
            ...
          ]
        }
      }
    ]
  }
}
```

## Cost Estimates

Moises API pricing (check current rates at https://developer.moises.ai/pricing):
- Typical song (~4 minutes): ~$0.10-0.20 per analysis
- Includes chords, beats, and optional lyrics
- Much more accurate than free audio analysis libraries

## Troubleshooting

### "S3 uploader not configured"
- Check AWS credentials are set
- Verify S3 bucket exists and is accessible
- Ensure bucket policy allows public read

### "401 Unauthorized" from Moises
- Verify API key is correct
- Check you have sufficient credits
- API key should be just the UUID, no "Bearer" prefix

### "Moises job failed"
- Check audio file is valid (MP3, WAV supported)
- Ensure file is accessible from S3 URL
- Try uploading shorter audio clip for testing

### S3 Upload Errors
- Check AWS credentials are valid
- Verify IAM permissions include `s3:PutObject`, `s3:PutObjectAcl`
- Ensure bucket exists in correct region

## Alternative: Pre-upload Audio

If you already have audio hosted somewhere public:

```python
from moises_api import MoisesAPI

api = MoisesAPI()
result = api.analyze_audio(
    audio_path="local_file.mp3",
    audio_url="https://your-server.com/audio.mp3"  # Skip S3 upload
)
```

## Security Notes

- S3 bucket should only allow public **read**, not write
- Use IAM roles with minimal required permissions
- Consider using temporary credentials
- Delete audio files from S3 after processing (auto-cleanup coming soon)
- Keep API keys in `.env`, never commit to git

## Next Steps

Once configured, the tool will automatically:
1. Use Moises for chord detection when API key is present
2. Use Moises transcribed lyrics if available (synced with chords!)
3. Fall back to Musixmatch lyrics if Moises doesn't transcribe
4. Generate professional chord charts with accurate timing
