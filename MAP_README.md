# B-Fleet Nostr Map Visualization

A real-time Flask web application that visualizes user and BO Box locations from Nostr events using Leaflet.js.

## Overview

This application fetches location data from the Nostr protocol (Damus relay) and displays it on an interactive map. It tracks:
- **3 Users**: St Louis (STL), Kansas City (KC), and Jefferson City (JCMO)
- **3 BO Boxes**: Corresponding BO Box locations for each city

## Features

✅ **Real-time Nostr Integration**: Fetches events from wss://relay.damus.io
✅ **Interactive Map**: Leaflet.js-powered map with custom markers
✅ **Auto-refresh**: Updates every 30 seconds
✅ **Custom Event Kind**: Uses replaceable event kind 30078
✅ **Geohash-based**: Locations encoded as geohashes for precision
✅ **Responsive UI**: Clean, modern interface with status indicators

## Quick Start

### 1. Setup (First Time Only)

```bash
# Activate virtual environment
source venv/bin/activate

# Install Flask (if not already installed)
pip install Flask

# Create JCMO identities and publish initial events
python setup_jcmo.py
```

### 2. Publish/Republish Events

```bash
# Republish all location events to the relay
python republish_events.py
```

This ensures all 6 identities (3 users + 3 BO boxes) have their location events on the Nostr relay.

### 3. Start the Web Server

```bash
# Start Flask app
python app.py
```

The server will start on:
- Local: http://127.0.0.1:5000
- Network: http://192.168.8.238:5000 (or your local IP)

### 4. View the Map

Open your browser and navigate to http://localhost:5000

You should see:
- A map centered on Missouri
- Blue markers for Users (STL, KC, JCMO)
- Red markers for BO Boxes (STL, KC, JCMO)
- Status bar showing connection status and counts

## Project Structure

```
B-Fleet/
├── app.py                      # Flask web server
├── config.py                   # Configuration (relay, event kind, etc.)
├── setup_jcmo.py              # Creates JCMO identities
├── republish_events.py        # Republishes all events to relay
├── keys.yaml                  # Stored identities (auto-generated)
├── templates/
│   └── index.html             # Leaflet.js map interface
├── requirements.txt           # Python dependencies
└── MAP_README.md             # This file
```

## How It Works

### 1. Identity Management
- Each location (STL, KC, JCMO) has 2 identities:
  - **User**: Represents a shipper/receiver
  - **BO Box**: Represents a box office location
- Identities stored in `keys.yaml` with npub/nsec pairs

### 2. Event Publishing
- Each identity publishes a **replaceable event** (kind 30078)
- Event content: geohash of the location
- Event tags: `["d", "location"]` and `["geohash", "<hash>"]`
- Published to Damus relay: wss://relay.damus.io

### 3. Data Flow
```
keys.yaml → republish_events.py → Nostr Relay
                                        ↓
                                   app.py (fetch)
                                        ↓
                                   /api/locations
                                        ↓
                                   index.html (Leaflet.js)
```

### 4. Map Visualization
- Flask serves the web interface
- JavaScript fetches data from `/api/locations` API
- Leaflet.js renders markers on OpenStreetMap
- Auto-refreshes every 30 seconds

## API Endpoints

### GET /
Returns the main map interface (HTML)

### GET /api/locations
Returns JSON with all locations:
```json
{
  "success": true,
  "locations": [
    {
      "lat": 38.627,
      "lon": -90.199,
      "geohash": "9yzger",
      "location": "STL",
      "type": "user",
      "npub": "npub1..."
    },
    ...
  ]
}
```

## Geohash Locations

| City | Coordinates | Geohash |
|------|-------------|---------|
| St Louis (STL) | 38.627°N, 90.199°W | 9yzger |
| Kansas City (KC) | 39.099°N, 94.578°W | 9yuwrv |
| Jefferson City (JCMO) | 38.5767°N, 92.1735°W | 9yy7qw |

## Troubleshooting

### No markers showing on map?

1. **Republish events**:
   ```bash
   python republish_events.py
   ```

2. **Wait a few seconds** for events to propagate on the relay

3. **Refresh the browser** (the map auto-refreshes every 30 seconds)

4. **Check the console** in browser DevTools for errors

### Events not fetching?

- Ensure the relay is accessible: wss://relay.damus.io
- Check that `keys.yaml` exists and has all 6 identities
- Verify Flask app is running without errors

### Map not loading?

- Check browser console for JavaScript errors
- Ensure internet connection (Leaflet.js loads from CDN)
- Verify Flask is serving on the correct port (5000)

## Configuration

Edit `config.py` to customize:

```python
RELAY_URL = "wss://relay.damus.io"  # Nostr relay
KIND_NEW_FEATURE = 30078             # Event kind
BO_BOX_ICON_URL = "..."             # Custom marker icon
```

## Development

### Adding New Locations

1. Add location to `config.py` LOCATIONS dict
2. Run `setup_jcmo.py` (modify for new location)
3. Run `republish_events.py`
4. Refresh the map

### Changing Event Structure

1. Update event creation in `republish_events.py`
2. Update event processing in `app.py`
3. Republish all events

## Security Notes

⚠️ **Important**: The `keys.yaml` file contains private keys (nsec). 

- Keep this file secure
- Do not commit to version control
- Add to `.gitignore`:
  ```bash
  echo "keys.yaml" >> .gitignore
  ```

## Dependencies

- Flask 3.0.0 - Web framework
- nostr 0.0.2 - Nostr protocol library
- PyYAML 6.0.1 - YAML parsing
- pygeohash 1.2.0 - Geohash encoding/decoding
- Leaflet.js 1.9.4 - Map visualization (CDN)

## License

Part of the B-Fleet project.
