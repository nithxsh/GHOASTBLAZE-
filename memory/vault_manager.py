import keyring
import json
import os

SERVICE_NAME = "GhostBlazeApp"
INDEX_FILE = os.path.join(os.path.dirname(__file__), 'vault_index.json')

def _load_index():
    if os.path.exists(INDEX_FILE):
        try:
            with open(INDEX_FILE, 'r') as f:
                return json.load(f)
        except:
            pass
    return []

def _save_index(systems):
    with open(INDEX_FILE, 'w') as f:
        json.dump(list(set(systems)), f)

def get_all_services():
    return _load_index()

def save_credentials(system, username, password):
    """Saves credentials securely using the OS credential manager."""
    try:
        data = json.dumps({"username": username, "password": password})
        keyring.set_password(SERVICE_NAME, system, data)
        
        systems = _load_index()
        if system not in systems:
            systems.append(system)
            _save_index(systems)
        return True
    except Exception as e:
        print(f"Failed to save credentials for {system}: {e}")
        return False

def get_credentials(system):
    """Retrieves credentials securely from the OS credential manager."""
    try:
        data = keyring.get_password(SERVICE_NAME, system)
        if data:
            return json.loads(data)
        return None
    except Exception as e:
        print(f"Failed to retrieve credentials for {system}: {e}")
        return None

def delete_credentials(system):
    try:
        keyring.delete_password(SERVICE_NAME, system)
        systems = _load_index()
        if system in systems:
            systems.remove(system)
            _save_index(systems)
        return True
    except Exception as e:
        print(f"Failed to delete credentials for {system}: {e}")
        return False

