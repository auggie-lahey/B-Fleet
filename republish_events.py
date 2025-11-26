#!/usr/bin/env python3
"""
Republish all location events to ensure they're on the relay
"""

import yaml
import time
import pygeohash as pgh
from nostr.key import PrivateKey
from nostr.event import Event
from nostr.relay_manager import RelayManager

def load_config():
    """Load configuration from YAML file."""
    with open('config.yaml', 'r') as f:
        return yaml.safe_load(f)

def create_geohash_event(private_key_hex, geohash):
    """Create a replaceable event with geohash content."""
    config = load_config()
    private_key = PrivateKey(bytes.fromhex(private_key_hex))
    
    tags = [
        ["d", "location"],
        ["geohash", geohash]
    ]
    
    event = Event(
        content=geohash,
        public_key=private_key.public_key.hex(),
        kind=config['kind_new_feature'],
        tags=tags
    )
    private_key.sign_event(event)
    return event

def main():
    config = load_config()
    print("=" * 60)
    print("Republishing All Location Events")
    print("=" * 60)
    
    # Load keys
    with open(config['yaml_file'], 'r') as f:
        keys = yaml.safe_load(f)
    
    # Connect to relay
    print(f"\nConnecting to relay: {config['relay_url']}")
    relay_manager = RelayManager()
    relay_manager.add_relay(config['relay_url'])
    relay_manager.open_connections({"cert_reqs": 0})
    time.sleep(2)
    
    try:
        print("\nPublishing events...")
        print("-" * 60)
        
        # Publish user events
        for location, user_data in keys['users'].items():
            geohash = user_data['geohash']
            event = create_geohash_event(user_data['hex_private'], geohash)
            relay_manager.publish_event(event)
            print(f"✓ Published {location} User event (geohash: {geohash})")
            print(f"  npub: {user_data['npub']}")
            time.sleep(0.5)
        
        print()
        
        # Publish BO Box events
        for location, bo_data in keys['bo_boxes'].items():
            geohash = bo_data['geohash']
            event = create_geohash_event(bo_data['hex_private'], geohash)
            relay_manager.publish_event(event)
            print(f"✓ Published {location} BO Box event (geohash: {geohash})")
            print(f"  npub: {bo_data['npub']}")
            time.sleep(0.5)
        
        print("\n" + "=" * 60)
        print("All events published successfully!")
        print("=" * 60)
        print(f"\nTotal: {len(keys['users'])} users + {len(keys['bo_boxes'])} BO boxes")
        print(f"Relay: {config['relay_url']}")
        print("\nWait a few seconds, then refresh the map to see the locations.")
        
    finally:
        relay_manager.close_connections()
        print("\n✓ Relay connections closed")

if __name__ == "__main__":
    main()
