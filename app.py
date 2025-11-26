#!/usr/bin/env python3
"""
Flask app for B-Fleet Nostr Map Visualization
Fetches and displays user/BO Box locations from Nostr events
Implements 16-step delivery state machine
"""

from flask import Flask, render_template, jsonify, request
import yaml
import time
import json
import pygeohash as pgh
import websocket
from nostr.key import PrivateKey
from nostr.event import Event
import uuid

app = Flask(__name__)

# Global package state
PACKAGE_ID = str(uuid.uuid4())
current_state = {
    'step': 0,
    'status': 'Not Started',
    'package_id': PACKAGE_ID,
    'last_geohash': None
}

# Define the 16-step workflow
WORKFLOW_STEPS = [
    {'step': 1, 'actor': 'shipper', 'location': 'KC', 'action': 'Request Delivery (KC to STL)', 'status': 'delivery_requested'},
    {'step': 2, 'actor': 'shipper', 'location': 'KC', 'action': 'Dropped Package at BO Box KC', 'status': 'dropped_at_kc'},
    {'step': 3, 'actor': 'bo_box_kc', 'location': 'KC', 'action': 'Acknowledge Package Receipt', 'status': 'kc_received'},
    {'step': 4, 'actor': 'driver_1', 'location': 'KC', 'action': 'Accept Delivery (KC to JCMO)', 'status': 'driver1_accepted'},
    {'step': 5, 'actor': 'bo_box_kc', 'location': 'KC', 'action': 'Handed Package to Driver 1', 'status': 'kc_handed_to_driver1'},
    {'step': 6, 'actor': 'driver_1', 'location': 'KC', 'action': 'Acknowledge Receipt from BO Box KC', 'status': 'driver1_received'},
    {'step': 7, 'actor': 'driver_1', 'location': 'JCMO', 'action': 'Dropped Package at BO Box JCMO', 'status': 'dropped_at_jcmo'},
    {'step': 8, 'actor': 'bo_box_jcmo', 'location': 'JCMO', 'action': 'Acknowledge Package Receipt', 'status': 'jcmo_received'},
    {'step': 9, 'actor': 'bo_box_jcmo', 'location': 'JCMO', 'action': 'Request Delivery (JCMO to STL)', 'status': 'jcmo_delivery_requested'},
    {'step': 10, 'actor': 'driver_2', 'location': 'JCMO', 'action': 'Accept Delivery (JCMO to STL)', 'status': 'driver2_accepted'},
    {'step': 11, 'actor': 'bo_box_jcmo', 'location': 'JCMO', 'action': 'Handed Package to Driver 2', 'status': 'jcmo_handed_to_driver2'},
    {'step': 12, 'actor': 'driver_2', 'location': 'JCMO', 'action': 'Acknowledge Receipt from JCMO', 'status': 'driver2_received'},
    {'step': 13, 'actor': 'driver_2', 'location': 'STL', 'action': 'Dropped Package at BO Box STL', 'status': 'dropped_at_stl'},
    {'step': 14, 'actor': 'bo_box_stl', 'location': 'STL', 'action': 'Acknowledge Package Receipt', 'status': 'stl_received'},
    {'step': 15, 'actor': 'bo_box_stl', 'location': 'STL', 'action': 'Notify Receiver for Pickup', 'status': 'receiver_notified'},
    {'step': 16, 'actor': 'receiver', 'location': 'STL', 'action': 'Acknowledge Package Pickup (Finalized)', 'status': 'completed'}
]

def load_config():
    """Load configuration from YAML file."""
    with open('config.yaml', 'r') as f:
        return yaml.safe_load(f)

def load_keys():
    """Load keys from YAML file."""
    config = load_config()
    with open(config['yaml_file'], 'r') as f:
        return yaml.safe_load(f)

def get_geohash_for_location(location):
    """Get geohash for a location from keys.yaml."""
    keys = load_keys()
    
    # Check users first
    if location in keys.get('users', {}):
        return keys['users'][location]['geohash']
    
    # Check BO boxes
    if location in keys.get('bo_boxes', {}):
        return keys['bo_boxes'][location]['geohash']
    
    return None

def get_actor_keys(actor_type, location=None):
    """Get the keys for a specific actor."""
    keys = load_keys()
    
    if actor_type == 'shipper':
        return keys['users']['KC']
    elif actor_type == 'receiver':
        return keys['users']['STL']
    elif actor_type == 'driver_1':
        return keys['drivers']['driver_1']
    elif actor_type == 'driver_2':
        return keys['drivers']['driver_2']
    elif actor_type.startswith('bo_box_'):
        location_name = actor_type.replace('bo_box_', '').upper()
        return keys['bo_boxes'][location_name]
    
    return None

def publish_nostr_event(actor_keys, status, next_geohash):
    """Publish a Nostr event for a delivery step."""
    config = load_config()
    
    # Create event content
    content = json.dumps({
        'package_id': PACKAGE_ID,
        'status': status,
        'next_geohash': next_geohash,
        'timestamp': int(time.time())
    })
    
    # Create private key
    private_key = PrivateKey(bytes.fromhex(actor_keys['hex_private']))
    
    # Create event with package_id tag
    event = Event(
        content=content,
        public_key=private_key.public_key.hex(),
        kind=config['kind_new_feature'],
        tags=[['package_id', PACKAGE_ID]]
    )
    
    private_key.sign_event(event)
    
    # Publish via WebSocket
    relay_url = config['relay_url']
    
    def on_open(ws):
        # Convert event to JSON manually
        event_json = {
            'id': event.id,
            'pubkey': event.public_key,
            'created_at': event.created_at,
            'kind': event.kind,
            'tags': event.tags,
            'content': event.content,
            'sig': event.signature
        }
        event_message = json.dumps(['EVENT', event_json])
        ws.send(event_message)
        time.sleep(0.5)
        ws.close()
    
    def on_error(ws, error):
        print(f"WebSocket error: {error}")
    
    ws = websocket.WebSocketApp(
        relay_url,
        on_open=on_open,
        on_error=on_error
    )
    
    import threading
    ws_thread = threading.Thread(target=ws.run_forever)
    ws_thread.daemon = True
    ws_thread.start()
    ws_thread.join(timeout=2)
    
    return True

def fetch_nostr_events():
    """Fetch all KIND_NEW_FEATURE events from the relay using direct WebSocket."""
    config = load_config()
    keys = load_keys()
    
    # Collect all public keys (users, bo_boxes, and drivers)
    all_pubkeys = []
    for user_data in keys['users'].values():
        all_pubkeys.append(user_data['hex_public'])
    for bo_data in keys['bo_boxes'].values():
        all_pubkeys.append(bo_data['hex_public'])
    for driver_data in keys.get('drivers', {}).values():
        all_pubkeys.append(driver_data['hex_public'])
    
    print(f"Fetching events for {len(all_pubkeys)} public keys...")
    
    # Build REQ message
    subscription_id = "b-fleet-map"
    req_message = json.dumps([
        "REQ",
        subscription_id,
        {
            "kinds": [config['kind_new_feature']],
            "authors": all_pubkeys
        }
    ])
    
    # Connect via WebSocket
    events = []
    received_eose = False
    
    def on_message(ws, message):
        nonlocal events, received_eose
        try:
            data = json.loads(message)
            if data[0] == "EVENT" and data[1] == subscription_id:
                # Parse event
                event_data = data[2]
                events.append(event_data)
            elif data[0] == "EOSE" and data[1] == subscription_id:
                received_eose = True
                ws.close()
        except Exception as e:
            print(f"Error parsing message: {e}")
    
    def on_error(ws, error):
        print(f"WebSocket error: {error}")
    
    def on_open(ws):
        ws.send(req_message)
    
    relay_url = config['relay_url']
    
    ws = websocket.WebSocketApp(
        relay_url,
        on_message=on_message,
        on_error=on_error,
        on_open=on_open
    )
    
    # Run with timeout
    import threading
    ws_thread = threading.Thread(target=ws.run_forever)
    ws_thread.daemon = True
    ws_thread.start()
    ws_thread.join(timeout=5)
    
    print(f"✓ Fetched {len(events)} events")
    return events

def process_events():
    """Process Nostr events and convert to map data."""
    keys = load_keys()
    events = fetch_nostr_events()
    
    # Create lookup maps
    pubkey_to_info = {}
    
    # Add users
    for location, user_data in keys['users'].items():
        pubkey_to_info[user_data['hex_public']] = {
            'location': location,
            'type': 'user',
            'npub': user_data['npub'],
            'name': f"User ({location})"
        }
    
    # Add BO boxes
    for location, bo_data in keys['bo_boxes'].items():
        pubkey_to_info[bo_data['hex_public']] = {
            'location': location,
            'type': 'bo_box',
            'npub': bo_data['npub'],
            'name': f"BO Box {location}"
        }
    
    # Add drivers
    for driver_id, driver_data in keys.get('drivers', {}).items():
        pubkey_to_info[driver_data['hex_public']] = {
            'location': driver_data.get('route', 'In Transit'),
            'type': 'driver',
            'npub': driver_data['npub'],
            'name': f"Driver {driver_id.split('_')[1]}"
        }
    
    # Process events
    map_data = []
    seen_pubkeys = set()
    
    for event in events:
        pubkey = event['pubkey']
        
        # Skip duplicates (keep most recent)
        if pubkey in seen_pubkeys:
            continue
        seen_pubkeys.add(pubkey)
        
        # Get geohash from content
        geohash = event['content'].strip()
        
        # Try to parse as JSON (for delivery events)
        try:
            content_json = json.loads(geohash)
            if 'next_geohash' in content_json:
                geohash = content_json['next_geohash']
        except:
            pass  # Not JSON, use as-is
        
        # Decode geohash to lat/lon
        try:
            lat, lon = pgh.decode(geohash)
        except Exception as e:
            print(f"Error decoding geohash {geohash}: {e}")
            continue
        
        # Get info about this pubkey
        info = pubkey_to_info.get(pubkey)
        if not info:
            print(f"Unknown pubkey: {pubkey}")
            continue
        
        map_data.append({
            'lat': lat,
            'lon': lon,
            'geohash': geohash,
            'location': info['location'],
            'type': info['type'],
            'npub': info['npub'],
            'name': info['name']
        })
    
    print(f"✓ Processed {len(map_data)} locations")
    return map_data

@app.route('/')
def index():
    """Render the main map page."""
    config = load_config()
    keys = load_keys()
    return render_template('index.html', 
                         bo_box_icon_url=config['bo_box_icon_url'],
                         workflow_steps=WORKFLOW_STEPS,
                         keys=keys)

@app.route('/api/locations')
def get_locations():
    """API endpoint to get all locations."""
    try:
        map_data = process_events()
        return jsonify({
            'success': True,
            'locations': map_data
        })
    except Exception as e:
        print(f"Error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500

@app.route('/api/state')
def get_state():
    """Get current delivery state."""
    return jsonify({
        'success': True,
        'state': current_state,
        'workflow': WORKFLOW_STEPS
    })

@app.route('/api/execute_step', methods=['POST'])
def execute_step():
    """Execute a delivery step."""
    global current_state
    
    try:
        data = request.json
        step_number = data.get('step')
        
        if step_number < 1 or step_number > 16:
            return jsonify({'success': False, 'error': 'Invalid step number'}), 400
        
        # Check if this is the next step
        if step_number != current_state['step'] + 1:
            return jsonify({'success': False, 'error': 'Steps must be executed in order'}), 400
        
        # Get step info
        step_info = WORKFLOW_STEPS[step_number - 1]
        
        # Get actor keys
        actor_keys = get_actor_keys(step_info['actor'], step_info['location'])
        if not actor_keys:
            return jsonify({'success': False, 'error': 'Actor keys not found'}), 500
        
        # Get next geohash
        next_geohash = get_geohash_for_location(step_info['location'])
        if not next_geohash:
            return jsonify({'success': False, 'error': 'Location geohash not found'}), 500
        
        # Publish Nostr event
        success = publish_nostr_event(actor_keys, step_info['status'], next_geohash)
        
        if success:
            # Update state
            current_state['step'] = step_number
            current_state['status'] = step_info['status']
            current_state['last_geohash'] = next_geohash
            
            return jsonify({
                'success': True,
                'state': current_state,
                'message': f"Step {step_number} completed: {step_info['action']}"
            })
        else:
            return jsonify({'success': False, 'error': 'Failed to publish event'}), 500
            
    except Exception as e:
        print(f"Error executing step: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/reset', methods=['POST'])
def reset_state():
    """Reset the delivery state."""
    global current_state, PACKAGE_ID
    
    PACKAGE_ID = str(uuid.uuid4())
    current_state = {
        'step': 0,
        'status': 'Not Started',
        'package_id': PACKAGE_ID,
        'last_geohash': None
    }
    
    return jsonify({
        'success': True,
        'state': current_state,
        'message': 'State reset successfully'
    })

if __name__ == '__main__':
    config = load_config()
    print("=" * 60)
    print("B-Fleet Nostr Map Visualization")
    print("=" * 60)
    print(f"Relay: {config['relay_url']}")
    print(f"Event Kind: {config['kind_new_feature']}")
    print(f"Package ID: {PACKAGE_ID}")
    print("=" * 60)
    app.run(debug=True, host='0.0.0.0', port=5000)
