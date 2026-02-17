import requests

def fetch_lrclib_lyrics(track_name, artist_name):
    # The LRCLIB search endpoint
    url = "https://lrclib.net/api/search"
    
    # Define our search parameters
    params = {
        "track_name": track_name,
        "artist_name": artist_name
    }
    
    # LRCLIB asks that you include a descriptive User-Agent 
    # to help them monitor traffic on their free servers.
    headers = {
        "User-Agent": "MyPythonLyricsFetcher/1.0 (your_email@example.com)"
    }
    
    try:
        # Make the GET request
        response = requests.get(url, params=params, headers=headers)
        response.raise_for_status()  # Check for HTTP errors
        
        data = response.json()
        
        if not data:
            return "No lyrics found for this search."
            
        # The API returns a list of potential matches. 
        # For simplicity, we'll grab the top result.
        top_match = data[0]
        
        # Extract the relevant data
        return {
            "track": top_match.get("trackName"),
            "artist": top_match.get("artistName"),
            "album": top_match.get("albumName"),
            "plain_lyrics": top_match.get("plainLyrics"),
            "synced_lyrics": top_match.get("syncedLyrics") # Time-stamped lyrics!
        }
        
    except requests.exceptions.RequestException as e:
        return f"A network error occurred: {e}"

# --- Example Usage ---
if __name__ == "__main__":
    # Let's search for the Oasis song from earlier
    result = fetch_lrclib_lyrics("Wonderwall", "Oasis")

    if isinstance(result, dict):
        print(f"Found: {result['track']} by {result['artist']} ({result['album']})\n")
        
        print("--- Standard Lyrics Preview ---")
        # Print just the first 4 lines so we don't flood the console
        if result['plain_lyrics']:
            print('\n'.join(result['plain_lyrics'].split('\n')[:4]))
            print("...\n")
            
        print("--- Synchronized Lyrics Preview (.lrc) ---")
        # Print the first 4 lines of the synced format
        if result['synced_lyrics']:
            print('\n'.join(result['synced_lyrics'].split('\n')[:4]))
            print("...")
    else:
        print(result)