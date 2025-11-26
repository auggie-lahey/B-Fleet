#!/usr/bin/env python3
"""
Setup script to create Jefferson City (JCMO) identities and publish events
"""

import os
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
    print("JCMO Identity Setup & Event Publishing")
    print("=" * 60)
    
    # Load existing keys.yaml or create from nostr_identities.yaml
    if os.path.exists(config['yaml_file']):
        with open(config['yaml_file'], 'r') as f:
            keys = yaml.safe_load(f)
        print(f"✓ Loaded existing {config['yaml_file']}")
    elif os.path.exists('nostr_identities.yaml'):
        with open('nostr_identities.yaml', 'r') as f:
            old_data = yaml.safe_load(f)
        
        # Convert to new format
        keys = {
            'users': {
                'STL': {
                    'npub': old_data['shipper']['npub'],
                    'nsec': old_data['shipper']['nsec'],
                    'hex_private': old_data['shipper']['hex_private'],
                    'hex_public': old_data['shipper']['hex_public'],
                    'geohash': old_data['geohashes']['stl'],
                    'type': 'user'
                },
                'KC': {
                    'npub': old_data['receiver']['npub'],
                    'nsec': old_data['receiver']['nsec'],
                    'hex_private': old_data['receiver']['hex_private'],
                    'hex_public': old_data['receiver']['hex_public'],
                    'geohash': old_data['geohashes']['kc'],
                    'type': 'user'
                }
            },
            'bo_boxes': {
                'STL': {
                    'npub': old_data['bo_box_stl']['npub'],
                    'nsec': old_data['bo_box_stl']['nsec'],
                    'hex_private': old_data['bo_box_stl']['hex_private'],
                    'hex_public': old_data['bo_box_stl']['hex_public'],
                    'geohash': old_data['geohashes']['stl'],
                    'type': 'bo_box'
                },
                'KC': {
                    'npub': old_data['bo_box_kc']['npub'],
                    'nsec': old_data['bo_box_kc']['nsec'],
                    'hex_private': old_data['bo_box_kc']['hex_private'],
                    'hex_public': old_data['bo_box_kc']['hex_public'],
                    'geohash': old_data['geohashes']['kc'],
                    'type': 'bo_box'
                }
            }
        }
        print("✓ Converted nostr_identities.yaml to keys.yaml format")
    else:
        keys = {'users': {}, 'bo_boxes': {}}
        print("✓ Created new keys structure")
    
    # Generate JCMO geohash
    jcmo_loc = config['locations']['JCMO']
    jcmo_geohash = generate_geohash(jcmo_loc['lat'], jcmo_loc['lon'])
    print(f"\nJCMO Geohash: {jcmo_geohash}")
    
    # Create JCMO identities if they don't exist
    if 'JCMO' not in keys['users']:
        print("\nCreating JCMO User identity...")
        jcmo_user = create_identity()
        jcmo_user['geohash'] = jcmo_geohash
        jcmo_user['type'] = 'user'
        keys['users']['JCMO'] = jcmo_user
        print(f"✓ JCMO User npub: {jcmo_user['npub']}")
    else:
        print("\n✓ JCMO User identity already exists")
    
    if 'JCMO' not in keys['bo_boxes']:
        print("\nCreating JCMO BO Box identity...")
        jcmo_bo = create_identity()
        jcmo_bo['geohash'] = jcmo_geohash
        jcmo_bo['type'] = 'bo_box'
        keys['bo_boxes']['JCMO'] = jcmo_bo
        print(f"✓ JCMO BO Box npub: {jcmo_bo['npub']}")
    else:
        print("\n✓ JCMO BO Box identity already exists")
    
    # Save updated keys.yaml
    with open(config['yaml_file'], 'w') as f:
        yaml.dump(keys, f, default_flow_style=False)
    print(f"\n✓ Saved updated {config['yaml_file']}")
    
    # Connect to relay and publish events
    print(f"\nConnecting to relay: {config['relay_url']}")
    relay_manager = RelayManager()
    relay_manager.add_relay(config['relay_url'])
    relay_manager.open_connections({"cert_reqs": 0})
    time.sleep(2)
    
    try:
        print("\n" + "=" * 60)
        print("Publishing JCMO Events")
        print("=" * 60)
        
        # Publish JCMO User event
        jcmo_user_event = create_geohash_event(
            keys['users']['JCMO']['hex_private'],
            jcmo_geohash
        )
        relay_manager.publish_event(jcmo_user_event)
        print(f"✓ Published JCMO User event (geohash: {jcmo_geohash})")
        time.sleep(1)
        
        # Publish JCMO BO Box event
        jcmo_bo_event = create_geohash_event(
            keys['bo_boxes']['JCMO']['hex_private'],
            jcmo_geohash
        )
        relay_manager.publish_event(jcmo_bo_event)
        print(f"✓ Published JCMO BO Box event (geohash: {jcmo_geohash})")
        time.sleep(1)
        
        print("\n" + "=" * 60)
        print("Summary")
        print("=" * 60)
        print(f"\nAll identities saved in: {config['yaml_file']}")
        print(f"\nJCMO User npub: {keys['users']['JCMO']['npub']}")
        print(f"JCMO BO Box npub: {keys['bo_boxes']['JCMO']['npub']}")
        print(f"\nEvents published to: {config['relay_url']}")
        print("=" * 60)
        
    finally:
        relay_manager.close_connections()
        print("\n✓ Relay connections closed")

if __name__ == "__main__":
    main()
