#!/usr/bin/env python3
"""
Test script to debug relay connection and event retrieval
"""

import yaml
import time
from nostr.filter import Filter
from nostr.relay_manager import RelayManager

def load_config():
    """Load configuration from YAML file."""
    with open('config.yaml', 'r') as f:
        return yaml.safe_load(f)

def load_keys():
    """Load keys from YAML file."""
    config = load_config()
    with open(config['yaml_file'], 'r') as f:
        return yaml.safe_load(f)

def test_relay():
    config = load_config()
    keys = load_keys()
    
    # Collect all public keys
    all_pubkeys = []
    for user_data in keys['users'].values():
        all_pubkeys.append(user_data['hex_public'])
    for bo_data in keys['bo_boxes'].values():
        all_pubkeys.append(bo_data['hex_public'])
    
    print(f"Testing relay: {config['relay_url']}")
    print(f"Looking for {len(all_pubkeys)} public keys")
    print(f"Event kind: {config['kind_new_feature']}")
    print("\nPublic keys:")
    for i, pk in enumerate(all_pubkeys, 1):
        print(f"  {i}. {pk}")
    
    # Connect to relay
    relay_manager = RelayManager()
    relay_manager.add_relay(config['relay_url'])
    
    # Test 1: Query with authors filter
    print("\n" + "=" * 60)
    print("Test 1: Query with authors filter")
    print("=" * 60)
    
    filters = Filter(
        kinds=[config['kind_new_feature']],
        authors=all_pubkeys
    )
    
    subscription_id = "test-1"
    relay_manager.add_subscription(subscription_id, filters)
    relay_manager.open_connections({"cert_reqs": 0})
    time.sleep(5)
    
    events = []
    while relay_manager.message_pool.has_events():
        event_msg = relay_manager.message_pool.get_event()
        events.append(event_msg.event)
    
    print(f"Received {len(events)} events")
    for event in events:
        print(f"  - Event from {event.public_key[:16]}... content: {event.content}")
    
    relay_manager.close_connections()
    
    # Test 2: Query without authors filter (get all kind 30078)
    print("\n" + "=" * 60)
    print("Test 2: Query without authors filter")
    print("=" * 60)
    
    relay_manager = RelayManager()
    relay_manager.add_relay(config['relay_url'])
    
    filters2 = Filter(
        kinds=[config['kind_new_feature']],
        limit=100
    )
    
    subscription_id2 = "test-2"
    relay_manager.add_subscription(subscription_id2, filters2)
    relay_manager.open_connections({"cert_reqs": 0})
    time.sleep(5)
    
    events2 = []
    while relay_manager.message_pool.has_events():
        event_msg = relay_manager.message_pool.get_event()
        events2.append(event_msg.event)
    
    print(f"Received {len(events2)} events")
    for event in events2:
        print(f"  - Event from {event.public_key[:16]}... content: {event.content}")
    
    relay_manager.close_connections()
    
    # Test 3: Query without any filters except kind
    print("\n" + "=" * 60)
    print("Test 3: Query with just kind (no tags)")
    print("=" * 60)
    
    relay_manager = RelayManager()
    relay_manager.add_relay(config['relay_url'])
    
    filters3 = Filter(
        kinds=[config['kind_new_feature']]
    )
    
    subscription_id3 = "test-3"
    relay_manager.add_subscription(subscription_id3, filters3)
    relay_manager.open_connections({"cert_reqs": 0})
    time.sleep(5)
    
    events3 = []
    while relay_manager.message_pool.has_events():
        event_msg = relay_manager.message_pool.get_event()
        events3.append(event_msg.event)
    
    print(f"Received {len(events3)} events")
    for event in events3:
        print(f"  - Event from {event.public_key[:16]}... content: {event.content}")
        print(f"    Tags: {event.tags}")
    
    relay_manager.close_connections()

if __name__ == "__main__":
    test_relay()
