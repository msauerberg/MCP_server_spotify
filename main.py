import os
from typing import List, Dict, Any
from dotenv import load_dotenv
import spotipy
from spotipy.oauth2 import SpotifyOAuth
from fastmcp import FastMCP

# Load variables from .env
load_dotenv()

# Access them
client_id = os.getenv("SPOTIFY_CLIENT_ID")
client_secret = os.getenv("SPOTIFY_CLIENT_SECRET")
redirect_uri = os.getenv("SPOTIFY_REDIRECT_URI")



sp = spotipy.Spotify(auth_manager=SpotifyOAuth(client_id=client_id,
                                               client_secret=client_secret,
                                               redirect_uri=redirect_uri,
                                               scope="user-top-read"))

mcp = FastMCP("Spotify Top Tracks")

# Mapping between country code and country name
_ALIASES = {
    "AD": "Andorra",
    "AR": "Argentina",
    "AU": "Australia",
    "AT": "Austria",
    "BE": "Belgium",
    "BO": "Bolivia",
    "BR": "Brazil",
    "BG": "Bulgaria",
    "CA": "Canada",
    "CL": "Chile",
    "CO": "Colombia",
    "CR": "Costa Rica",
    "CY": "Cyprus",
    "CZ": "Czech Republic",
    "DK": "Denmark",
    "DO": "Dominican Republic",
    "EC": "Ecuador",
    "SV": "El Salvador",
    "EE": "Estonia",
    "FI": "Finland",
    "FR": "France",
    "DE": "Germany",
    "GR": "Greece",
    "GT": "Guatemala",
    "HN": "Honduras",
    "HK": "Hong Kong",
    "HU": "Hungary",
    "IS": "Iceland",
    "ID": "Indonesia",
    "IE": "Ireland",
    "IT": "Italy",
    "JP": "Japan",
    "LV": "Latvia",
    "LI": "Liechtenstein",
    "LT": "Lithuania",
    "LU": "Luxembourg",
    "MY": "Malaysia",
    "MT": "Malta",
    "MX": "Mexico",
    "MC": "Monaco",
    "NL": "Netherlands",
    "NZ": "New Zealand",
    "NI": "Nicaragua",
    "NO": "Norway",
    "PA": "Panama",
    "PY": "Paraguay",
    "PE": "Peru",
    "PH": "Philippines",
    "PL": "Poland",
    "PT": "Portugal",
    "SG": "Singapore",
    "ES": "Spain",
    "SK": "Slovakia",
    "SE": "Sweden",
    "CH": "Switzerland",
    "TW": "Taiwan",
    "TR": "Turkey",
    "GB": "United Kingdom",
    "US": "United States",
    "UY": "Uruguay",
}


def _normalize_country_code(value: str) -> str:
    """
    Normalize a country input into a valid Spotify market code.

    - If `value` is an ISO alpha-2 code (e.g., "DE"), it is returned as-is
      (if present in _ALIASES).
    - If `value` is a country name (e.g., "Germany"), it is mapped to its code
      using _ALIASES.
    - Raises ValueError if no match is found or the market is not supported.
    """
    if not value:
        raise ValueError("Country must be provided")

    val = str(value).strip()

    # Case 1: already a code
    code = val.upper()
    if code in _ALIASES:
        return code

    # Case 2: match by country name
    for k, v in _ALIASES.items():
        if v.lower() == val.lower():
            return k

    # No match found
    raise ValueError("Country code or name is not valid or not available in this market")

# The first tool
@mcp.tool
def get_top_tracks_country(artist_name: str, country: str = "DE") -> List[Dict[str, Any]]:
    """
    Returns the top tracks for 'artist_name' in the specified country.
    'country' can be:
      - ISO alpha-2 code like 'DE' or 'de'
      - full country name like 'Germany'. Must be the country name in English
    Returns: list of dicts, each with keys: track_name, artist_name, and album
    """
    # validate inputs
    artist_name = (artist_name or "").strip()
    if not artist_name:
        raise ValueError("artist_name must be provided")

    code = _normalize_country_code(country)

    # search artist
    res = sp.search(q=f"artist:{artist_name}", type="artist", limit=1)
    artists = res.get("artists", {}).get("items", [])
    if not artists:
        raise ValueError(f"Artist '{artist_name}' not found on Spotify.")
    artist_id = artists[0]["id"]

    top = sp.artist_top_tracks(artist_id, country=code).get("tracks", [])

    out = []
    for t in top:
        out.append({
            "track_name": t.get("name"),
            "artist_name": ", ".join([a.get("name") for a in t.get("artists", []) if a.get("name")]),
            "album": t.get("album", {}).get("name")
        })
    return out


# Second tool
@mcp.tool
def get_user_top_tracks(limit: int = 10, time_range: str = "medium_term") -> list[dict]:
    """
    Fetch the current user's top tracks and return a list of dictionaries with:
      - 'song'   : track name (string)
      - 'artist' : comma-separated artist names (string)

    Parameters
    ----------
    limit : int, optional
        Number of tracks to fetch (default 10).
    time_range : str, optional
        One of "short_term", "medium_term", "long_term" (default "medium_term").

    Returns
    -------
    list of dict
        Each dict has keys 'song' and 'artist'.
    """
    try:
        resp = sp.current_user_top_tracks(limit=limit, time_range=time_range)
    except Exception as e:
        raise RuntimeError(f"Error in Authenticated Spotipy client: {e}") from e

    items = resp.get("items", []) or []
    rows = []
    seen = set()

    for t in items:
        name = t.get("name", "")
        artists_list = [a.get("name", "") for a in t.get("artists", [])]
        artist_str = ", ".join([a for a in artists_list if a])

        key = (name, artist_str)
        if key in seen:
            continue
        seen.add(key)

        rows.append({"song": name, "artist": artist_str})

    return rows

if __name__ == "__main__":
    mcp.run(transport = "stdio")
