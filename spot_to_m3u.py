import argparse
import random
import string
import hashlib
import requests
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
from spotipy.cache_handler import MemoryCacheHandler
from thefuzz import process, fuzz

# --- HELPER FUNCTIONS ---

def parse_arguments():
    parser = argparse.ArgumentParser(description="Sync Spotify Playlist directly to Navidrome via API.")
    parser.add_argument('--spotify-id', required=True, help="Spotify Client ID")
    parser.add_argument('--spotify-secret', required=True, help="Spotify Client Secret")
    parser.add_argument('--playlist', required=True, help="Spotify Playlist URL")
    parser.add_argument('--nd-url', required=True, help="Navidrome URL (e.g. https://music.yours.com)")
    parser.add_argument('--nd-user', required=True, help="Navidrome Username")
    parser.add_argument('--nd-pass', required=True, help="Navidrome Password")
    parser.add_argument('--name', help="Name for the new playlist (defaults to Spotify playlist name)")
    parser.add_argument('--public', action='store_true', help="Make playlist public")
    return parser.parse_args()

def get_auth_params(user, password):
    """Generates Subsonic/Navidrome authentication parameters."""
    salt = ''.join(random.choices(string.ascii_letters + string.digits, k=6))
    token = hashlib.md5((password + salt).encode('utf-8')).hexdigest()
    return {
        'u': user,
        't': token,
        's': salt,
        'v': '1.16.1',
        'c': 'SpotifyImporter',
        'f': 'json'
    }

# --- SPOTIFY LOGIC ---

def get_spotify_playlist_data(client_id, client_secret, playlist_url):
    print("Connecting to Spotify...")
    # MemoryCacheHandler fixes the "Couldn't write token to cache" warning
    auth_manager = SpotifyClientCredentials(
        client_id=client_id, 
        client_secret=client_secret,
        cache_handler=MemoryCacheHandler()
    )
    sp = spotipy.Spotify(auth_manager=auth_manager)
    
    try:
        pl_meta = sp.playlist(playlist_url)
        pl_name = pl_meta['name']
        
        results = sp.playlist_items(playlist_url)
        tracks = results['items']
        while results['next']:
            results = sp.next(results)
            tracks.extend(results['items'])
            
        clean_tracks = []
        for item in tracks:
            track = item['track']
            if track:
                artist = track['artists'][0]['name']
                title = track['name']
                # Clean up title: remove things like " - 2011 Remaster" to improve matches
                simple_title = title.split(' - ')[0] 
                
                clean_tracks.append({
                    'artist': artist, 
                    'title': simple_title, # Search using the cleaner title
                    'orig_title': title
                })
        
        return pl_name, clean_tracks
    except Exception as e:
        print(f"Spotify Error: {e}")
        exit(1)

# --- NAVIDROME LOGIC ---

def smart_search(target_artist, target_title, base_url, auth_params):
    """
    Searches Navidrome for the TITLE only, then filters results by ARTIST.
    """
    search_params = auth_params.copy()
    search_params['query'] = target_title
    search_params['songCount'] = 20  # Get more candidates to filter through
    
    try:
        r = requests.get(f"{base_url}/rest/search3", params=search_params)
        data = r.json()
        
        if 'subsonic-response' in data and 'searchResult3' in data['subsonic-response']:
            result = data['subsonic-response']['searchResult3']
            if 'song' in result:
                candidates = result['song']
                
                best_match = None
                highest_score = 0

                # Loop through candidates and check the ARTIST
                for song in candidates:
                    # Score the Artist Match
                    artist_score = fuzz.token_set_ratio(target_artist, song['artist'])
                    # Score the Title Match (to confirm)
                    title_score = fuzz.token_set_ratio(target_title, song['title'])
                    
                    # We average the scores, but weight Artist heavily
                    # If artist doesn't match well, we skip.
                    if artist_score < 70: 
                        continue
                        
                    avg_score = (artist_score + title_score) / 2
                    
                    if avg_score > highest_score and avg_score > 80:
                        highest_score = avg_score
                        best_match = song

                if best_match:
                    return best_match['id'], f"{best_match['artist']} - {best_match['title']}"

        return None, None
    except Exception as e:
        # print(f"DEBUG: Error searching for {target_title}: {e}")
        return None, None

def create_playlist(base_url, auth_params, name, song_ids, public=False):
    print(f"\nCreating playlist '{name}' with {len(song_ids)} songs...")
    
    params = auth_params.copy()
    params['name'] = name
    params['songId'] = song_ids 
    if public:
        params['public'] = 'true'
    
    try:
        r = requests.post(f"{base_url}/rest/createPlaylist", params=params)
        r.raise_for_status()
        
        resp = r.json()
        if resp['subsonic-response']['status'] == 'ok':
            print("SUCCESS! Playlist created successfully on Navidrome.")
        else:
            err = resp['subsonic-response'].get('error', {})
            print(f"FAILED. Server returned error: {err.get('message')}")
            
    except Exception as e:
        print(f"API Error during creation: {e}")

# --- MAIN ---

if __name__ == "__main__":
    args = parse_arguments()
    
    default_name, sp_tracks = get_spotify_playlist_data(args.spotify_id, args.spotify_secret, args.playlist)
    
    final_playlist_name = args.name if args.name else default_name
    print(f"Target Playlist: {final_playlist_name} ({len(sp_tracks)} tracks)")
    
    nd_base_url = args.nd_url.rstrip('/')
    auth = get_auth_params(args.nd_user, args.nd_pass)
    
    found_ids = []
    missing_count = 0
    
    print("Matching tracks against server (Smart Search)...")
    
    for track in sp_tracks:
        song_id, match_name = smart_search(track['artist'], track['title'], nd_base_url, auth)
        
        display_name = f"{track['artist']} - {track['title']}"
        
        if song_id:
            found_ids.append(song_id)
            print(f"[FOUND] {display_name} -> {match_name}")
        else:
            missing_count += 1
            print(f"[MISS ] {display_name}")
            # Optional: Retry with just the first 2 words of the title if strict match failed
            # This helps with "Song Title (Feat. X)" vs "Song Title" mismatch
            
    if found_ids:
        create_playlist(nd_base_url, auth, final_playlist_name, found_ids, args.public)
        print(f"\nSummary: {len(found_ids)} matched, {missing_count} missing.")
    else:
        print("\nNo matching songs found on server. Playlist not created.")
