# B-Fleet Nostr Integration

A Python-based Nostr integration for the B-Fleet project that manages identities for shippers, receivers, and BO (Box Office) locations using geohash-based positioning.

## Overview

This project creates and manages Nostr identities (npub/nsec pairs) for:
- **Shipper** - Located in St Louis (geohash: 9yzger)
- **Receiver** - Located in Kansas City (geohash: 9yuwrv)
- **BO Box STL** - St Louis BO Box location
- **BO Box KC** - Kansas City BO Box location

## Features

- ✅ Automatic identity creation and persistence in YAML
- ✅ Conditional recreation (only creates new identities if YAML doesn't exist)
- ✅ Publishes standard geohash messages to Nostr
- ✅ Creates profiles for BO Box locations
- ✅ Publishes custom replaceable events (kind 30078) with nearby BO Box lists
- ✅ Uses Damus relay (wss://relay.damus.io)

## Installation

1. Create and activate a virtual environment:
```bash
python3 -m venv venv
source venv/bin/activate
```

2. Install dependencies:
```bash
pip install nostr pyyaml pygeohash
```

## Usage

### First Run (Create Identities)
```bash
python nostr_fleet.py
```

This will:
1. Generate 4 new Nostr identities
2. Save them to `nostr_identities.yaml`
3. Publish geohash messages from shipper and receiver
4. Create profiles for both BO Box locations
5. Publish custom replaceable events linking each user to their nearest BO Box

### Subsequent Runs (Use Existing Identities)
```bash
python nostr_fleet.py
```

The script will load existing identities from the YAML file and publish new events.

### Force Recreation of Identities
```bash
python nostr_fleet.py --recreate
```

This will create new identities even if the YAML file exists.

## File Structure

```
B-Fleet/
├── nostr_fleet.py              # Main script
├── nostr_identities.yaml       # Stored identities (auto-generated)
├── custom_event_kind.json      # Custom event kind definition
├── README.md                   # This file
└── venv/                       # Virtual environment
```

## Custom Event Kind

The project uses a custom replaceable event kind (30078) for tracking nearby BO Boxes:

```json
{
  "kind": 30078,
  "description": "Replaceable BO Box Location List",
  "structure": {
    "content": "JSON with bo_boxes array and timestamp",
    "tags": [
      ["d", "bo-box-list"],
      ["title", "Nearby BO Boxes"],
      ["description", "List of BO Box geohashes in proximity"]
    ]
  }
}
```

This is a parameterized replaceable event (30000-39999 range) that can be updated. The 'd' tag makes it replaceable per user.

## Geohash Locations

- **St Louis**: 38.627°N, 90.199°W → Geohash: `9yzger`
- **Kansas City**: 39.099°N, 94.578°W → Geohash: `9yuwrv`

## Event Flow

1. **Standard Messages (Kind 1)**: Each run publishes geohash messages from shipper and receiver
2. **Profile Events (Kind 0)**: BO Box profiles with geohash usernames and descriptions
3. **Custom Events (Kind 30078)**: Replaceable events containing lists of nearby BO Box npubs

## Security Note

⚠️ The `nostr_identities.yaml` file contains private keys (nsec). Keep this file secure and do not commit it to version control. Add it to `.gitignore`:

```bash
echo "nostr_identities.yaml" >> .gitignore
```

## Dependencies

- `nostr` - Python Nostr library
- `pyyaml` - YAML file handling
- `pygeohash` - Geohash encoding/decoding

## License

This project is part of the B-Fleet system.
