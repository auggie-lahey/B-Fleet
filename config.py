"""
Configuration file for B-Fleet Nostr Map Visualization
"""

# Relay Configuration
RELAY_URL = "wss://k6dpciogx4fabnipku6wlce4rjv3ffjhv6gcundcxvxn6poeq2hcn3id.local"
#"wss://relay.damus.io"
# Event Kind
KIND_NEW_FEATURE = 30078

# File Paths
YAML_FILE = "keys.yaml"

# Map Configuration
BO_BOX_ICON_URL = "https://raw.githubusercontent.com/pointhi/leaflet-color-markers/master/img/marker-icon-2x-red.png"

# Location Data
LOCATIONS = {
    "STL": {"name": "St Louis", "lat": 38.627, "lon": -90.199},
    "KC": {"name": "Kansas City", "lat": 39.099, "lon": -94.578},
    "JCMO": {"name": "Jefferson City", "lat": 38.5767, "lon": -92.1735}
}
