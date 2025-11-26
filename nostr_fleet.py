#!/usr/bin/env python3
"""
B-Fleet Nostr Integration
Creates and manages Nostr identities for shipper, receiver, and BO boxes.
Publishes geohash-based messages and custom replaceable events.
"""

import os
import json
import yaml
import argparse
import pygeohash as pgh
from nostr.key import PrivateKey
from nostr.event import Event
from nostr.relay_manager import RelayManager
from nostr.message_type import ClientMessageType
import time

# Configuration
YAML_FILE = "nostr_identities.yaml"
EVENT_KIND_FILE = "custom_event_kind.json"
DAMUS_RELAY = "wss://relay.damus.io"

# Geohash locations
STL_LAT, STL_LON = 38.627, -90.199  # St Louis
KC_LAT, KC_LON = 39.099, -94.578    # Kansas City

def generate_geohash(lat, lon, precision=6):
    """Generate a geohash for given coordinates."""
    return pgh.encode(lat, lon, precision=precision)

def create_identity():
    """Create a new Nostr identity (npub/nsec pair)."""
    private_key = PrivateKey()
    public_key = private_key.public_key
    return {
        'nsec': private_key.bech32(),
        'npub': public_key.bech32(),
        'hex_private': private_key.hex(),
        'hex_public': public_key.hex()
    }

def load_or_create_identities(force_recreate=False):
    """Load identities from YAML or create new ones if needed."""
    stl_geohash = generate_geohash(STL_LAT, STL_LON)
    kc_geohash = generate_geohash(KC_LAT, KC_LON)
    
    # Check if YAML exists and has all required identities
    if os.path.exists(YAML_FILE) and not force_recreate:
        with open(YAML_FILE, 'r') as f:
            data = yaml.safe_load(f)
            if data and all(key in data for key in ['shipper', 'receiver', 'bo_box_stl', 'bo_box_kc']):
                print("✓ Loaded existing identities from YAML")
                return data
    
    # Create new identities
    print("Creating new Nostr identities...")
    identities = {
        'shipper': create_identity(),
        'receiver': create_identity(),
        'bo_box_stl': create_identity(),
        'bo_box_kc': create_identity(),
        'geohashes': {
            'stl': stl_geohash,
            'kc': kc_geohash
        }
    }
    
    # Save to YAML
    with open(YAML_FILE, 'w') as f:
        yaml.dump(identities, f, default_flow_style=False)
    
    print(f"✓ Created and saved new identities to {YAML_FILE}")
    return identities

def load_event_kind_config():
    """Load the custom event kind configuration."""
    with open(EVENT_KIND_FILE, 'r') as f:
        return json.load(f)

def publish_event(relay_manager, event):
    """Publish an event to the relay."""
    relay_manager.publish_event(event)
    time.sleep(1)  # Give relay time to process

def create_profile_event(private_key_hex, name, about, geohash):
    """Create a profile metadata event (kind 0)."""
    private_key = PrivateKey(bytes.fromhex(private_key_hex))
    
    profile_data = {
        "name": name,
        "about": about,
        "display_name": geohash
    }
    
    event = Event(
        content=json.dumps(profile_data),
        public_key=private_key.public_key.hex(),
        kind=0
    )
    private_key.sign_event(event)
    return event

def create_geohash_message(private_key_hex, geohash):
    """Create a standard text note (kind 1) with just a geohash."""
    private_key = PrivateKey(bytes.fromhex(private_key_hex))
    
    event = Event(
        content=geohash,
        public_key=private_key.public_key.hex(),
        kind=1
    )
    private_key.sign_event(event)
    return event

def create_custom_replaceable_event(private_key_hex, bo_box_geohashes, event_kind_config):
    """Create a custom replaceable event with BO box list."""
    private_key = PrivateKey(bytes.fromhex(private_key_hex))
    
    # Format the content as a JSON list of geohashes
    content = json.dumps({
        "bo_boxes": bo_box_geohashes,
        "timestamp": int(time.time())
    })
    
    # Get kind from config
    kind = event_kind_config['kind']
    
    # Create tags from config structure
    tags = [
        ["d", "bo-box-list"],
        ["title", "Nearby BO Boxes"],
        ["description", "List of BO Box geohashes in proximity"]
    ]
    
    event = Event(
        content=content,
        public_key=private_key.public_key.hex(),
        kind=kind,
        tags=tags
    )
    private_key.sign_event(event)
    return event

def main():
    parser = argparse.ArgumentParser(description='B-Fleet Nostr Integration')
    parser.add_argument('--recreate', action='store_true', 
                       help='Force recreation of identities even if YAML exists')
    args = parser.parse_args()
    
    print("=" * 60)
    print("B-Fleet Nostr Integration")
    print("=" * 60)
    
    # Load or create identities
    identities = load_or_create_identities(force_recreate=args.recreate)
    
    # Load event kind configuration
    event_kind_config = load_event_kind_config()
    
    # Get geohashes
    stl_geohash = identities['geohashes']['stl']
    kc_geohash = identities['geohashes']['kc']
    
    print(f"\nGeohashes:")
    print(f"  St Louis: {stl_geohash}")
    print(f"  Kansas City: {kc_geohash}")
    
    # Initialize relay manager
    print(f"\nConnecting to relay: {DAMUS_RELAY}")
    relay_manager = RelayManager()
    relay_manager.add_relay(DAMUS_RELAY)
    relay_manager.open_connections({"cert_reqs": 0})  # Disable SSL verification for simplicity
    time.sleep(2)  # Wait for connection
    
    try:
        # 1. Publish standard geohash messages
        print("\n" + "=" * 60)
        print("Publishing standard geohash messages...")
        print("=" * 60)
        
        shipper_msg = create_geohash_message(
            identities['shipper']['hex_private'],
            stl_geohash
        )
        print(f"✓ Shipper message (STL geohash): {stl_geohash}")
        publish_event(relay_manager, shipper_msg)
        
        receiver_msg = create_geohash_message(
            identities['receiver']['hex_private'],
            kc_geohash
        )
        print(f"✓ Receiver message (KC geohash): {kc_geohash}")
        publish_event(relay_manager, receiver_msg)
        
        # 2. Create profiles for BO box npubs
        print("\n" + "=" * 60)
        print("Creating BO Box profiles...")
        print("=" * 60)
        
        stl_profile = create_profile_event(
            identities['bo_box_stl']['hex_private'],
            stl_geohash,
            f"geohash for BO Box {stl_geohash}",
            stl_geohash
        )
        print(f"✓ STL BO Box profile: {stl_geohash}")
        publish_event(relay_manager, stl_profile)
        
        kc_profile = create_profile_event(
            identities['bo_box_kc']['hex_private'],
            kc_geohash,
            f"geohash for BO Box {kc_geohash}",
            kc_geohash
        )
        print(f"✓ KC BO Box profile: {kc_geohash}")
        publish_event(relay_manager, kc_profile)
        
        # 3. Publish custom replaceable events
        print("\n" + "=" * 60)
        print("Publishing custom replaceable events...")
        print("=" * 60)
        
        # Shipper's nearest BO box is STL
        shipper_event = create_custom_replaceable_event(
            identities['shipper']['hex_private'],
            [identities['bo_box_stl']['npub']],
            event_kind_config
        )
        print(f"✓ Shipper event (nearest: STL BO Box)")
        publish_event(relay_manager, shipper_event)
        
        # Receiver's nearest BO box is KC
        receiver_event = create_custom_replaceable_event(
            identities['receiver']['hex_private'],
            [identities['bo_box_kc']['npub']],
            event_kind_config
        )
        print(f"✓ Receiver event (nearest: KC BO Box)")
        publish_event(relay_manager, receiver_event)
        
        print("\n" + "=" * 60)
        print("Summary")
        print("=" * 60)
        print(f"\nIdentities saved in: {YAML_FILE}")
        print(f"Event kind config: {EVENT_KIND_FILE}")
        print(f"\nShipper npub: {identities['shipper']['npub']}")
        print(f"Receiver npub: {identities['receiver']['npub']}")
        print(f"STL BO Box npub: {identities['bo_box_stl']['npub']}")
        print(f"KC BO Box npub: {identities['bo_box_kc']['npub']}")
        print(f"\nAll events published to: {DAMUS_RELAY}")
        print("=" * 60)
        
    finally:
        relay_manager.close_connections()
        print("\n✓ Relay connections closed")

if __name__ == "__main__":
    main()
