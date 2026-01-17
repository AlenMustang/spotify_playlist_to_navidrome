# Spotify to Navidrome Playlist Sync

This Python script imports playlists from **Spotify** directly into your self-hosted **Navidrome** server via the Subsonic API.

It fetches songs from a public Spotify playlist, uses "Smart Search" to find the corresponding tracks in your local Navidrome library (matching Title and Artist fuzzily), and automatically creates the playlist on your server.

**No manual file uploads required.** The playlist appears instantly in your Navidrome player.

## Features

* **API-to-API Sync:** Connects directly to Spotify and Navidrome APIs.
* **Smart Matching:** Uses fuzzy logic to match songs even if filenames differ (e.g., handles "Remastered" or "Feat." differences).
* **Memory Caching:** Avoids creating annoying `.cache` files in your directory.
* **Clean Titles:** Automatically strips unnecessary metadata (like "- Band Version") from Spotify titles to improve search hit rates.

## Prerequisites

* Python 3.x
* A Navidrome Server
* A Spotify Developer Account (Client ID and Secret)

## Installation

1.  Clone this repository:
    ```bash
    git clone [https://github.com/yourusername/spotify-to-navidrome.git](https://github.com/yourusername/spotify-to-navidrome.git)
    cd spotify-to-navidrome
    ```

2.  Install the required libraries:
    ```bash
    pip install -r requirements.txt
    ```

## Configuration

You need credentials for both Spotify and Navidrome.

### 1. Get Spotify Credentials
* Go to the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard/).
* Create an App.
* Copy the **Client ID** and **Client Secret**.

### 2. Get Navidrome Info
* **URL:** Your full server URL (e.g., `https://music.myserver.com`).
* **User/Pass:** Your standard login credentials.

## Usage

Run the script from the command line, passing your credentials as arguments:

```bash
python spotify_to_navidrome_smart.py \
  --spotify-id "YOUR_SPOTIFY_CLIENT_ID" \
  --spotify-secret "YOUR_SPOTIFY_CLIENT_SECRET" \
  --playlist "[https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M](https://open.spotify.com/playlist/37i9dQZF1DXcBWIGoYBM5M)" \
  --nd-url "[https://music.yourdomain.com](https://music.yourdomain.com)" \
  --nd-user "your_username" \
  --nd-pass "your_password"


