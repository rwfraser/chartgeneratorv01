curl --request POST \
	--url https://developer.moises.ai/api/media \
	--header 'Authorization: your-api-key-here' \
	--header 'Content-Type: application/json' \
	--data '{
  "inputUrl": "https://your-server.com/audio.m4a",
  "operations": [
    {
      "type": "BEATS_CHORDS"
    }
  ]
}'