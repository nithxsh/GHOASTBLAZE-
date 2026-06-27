import json
import os
import uuid
from datetime import datetime

class HistoryManager:
    def __init__(self, filename="chat_history.json"):
        self.filename = filename
        data = self.load()
        self.sessions = data.get("sessions", {})
        self.favorites = data.get("favorites", [])
        self.deleted_sessions = data.get("deleted_sessions", {})
        self.deleted_messages = data.get("deleted_messages", [])
        self.gallery = data.get("gallery", [])
        
    def load(self):
        if not os.path.exists(self.filename):
            return {"sessions": {}}
        try:
            with open(self.filename, 'r', encoding='utf-8') as f:
                content = json.load(f)
                # Migration for old format which was just a dict of sessions
                if "sessions" not in content and isinstance(content, dict):
                    # If it has keys like UUIDs, it's the old format
                    if any(len(k) == 36 for k in content.keys()):
                        return {"sessions": content}
                return content
        except Exception as e:
            print(f"Error loading history: {e}")
            return {"sessions": {}}
            
    def save(self):
        try:
            with open(self.filename, 'w', encoding='utf-8') as f:
                json.dump({
                    "sessions": self.sessions,
                    "favorites": self.favorites,
                    "deleted_sessions": self.deleted_sessions,
                    "deleted_messages": self.deleted_messages,
                    "gallery": self.gallery
                }, f, indent=4)
        except Exception as e:
            print(f"Error saving history: {e}")

    def create_session(self, title="New Chat"):
        session_id = str(uuid.uuid4())
        self.sessions[session_id] = {
            "title": title,
            "created_at": datetime.now().isoformat(),
            "messages": [],
            "pinned": False
        }
        self.save()
        return session_id
        
    def add_message(self, session_id, role, content):
        if session_id in self.sessions:
            self.sessions[session_id]["messages"].append({
                "role": role, # "user" or "assistant"
                "content": content,
                "timestamp": datetime.now().isoformat()
            })
            
            # Auto-generate title from first user message if title is "New Chat"
            if role == "user" and self.sessions[session_id]["title"] == "New Chat":
                title_text = content.strip()
                if title_text:
                    self.sessions[session_id]["title"] = title_text[:30] + ("..." if len(title_text) > 30 else "")
                else:
                    self.sessions[session_id]["title"] = "Image Upload"
                
            self.save()
            
    def get_session(self, session_id):
        return self.sessions.get(session_id, None)
        
    def get_all_sessions(self):
        # Sort by pinned first, then created_at descending
        sorted_sessions = sorted(
            self.sessions.items(), 
            key=lambda x: (not x[1].get("pinned", False), x[1].get("created_at", "")), 
            reverse=False # Wait, if not pinned is False, it comes first (0 < 1). So False (pinned) comes first. 
            # Actually, let's just do custom sort.
        )
        # Fix sort: Pinned (True) should be first, then newer dates.
        sorted_sessions.sort(key=lambda x: x[1].get("created_at", ""), reverse=True)
        sorted_sessions.sort(key=lambda x: x[1].get("pinned", False), reverse=True)
        
        return [{"id": k, "title": v["title"], "pinned": v.get("pinned", False)} for k, v in sorted_sessions]
        
    def delete_session(self, session_id):
        if session_id in self.sessions:
            session_data = self.sessions.pop(session_id)
            session_data['deleted_at'] = datetime.now().isoformat()
            self.deleted_sessions[session_id] = session_data
            self.save()

    def delete_message(self, session_id, msg_index):
        if session_id in self.sessions:
            try:
                msg = self.sessions[session_id]["messages"].pop(msg_index)
                msg['deleted_at'] = datetime.now().isoformat()
                msg['original_session'] = session_id
                # Generate a unique ID for the deleted message
                msg_id = str(uuid.uuid4())
                self.deleted_messages.append({"id": msg_id, "data": msg})
                self.save()
            except IndexError:
                pass

    def purge_old_deleted_items(self):
        now = datetime.now()
        thirty_days = 30 * 24 * 60 * 60 # seconds
        
        # Purge sessions
        to_remove_sessions = []
        for sid, sdata in self.deleted_sessions.items():
            del_at = datetime.fromisoformat(sdata.get('deleted_at', now.isoformat()))
            if (now - del_at).total_seconds() > thirty_days:
                to_remove_sessions.append(sid)
        for sid in to_remove_sessions:
            del self.deleted_sessions[sid]
            
        # Purge messages
        new_del_msgs = []
        for m in self.deleted_messages:
            del_at = datetime.fromisoformat(m['data'].get('deleted_at', now.isoformat()))
            if (now - del_at).total_seconds() <= thirty_days:
                new_del_msgs.append(m)
        self.deleted_messages = new_del_msgs
        self.save()

    def restore_session(self, session_id):
        if session_id in self.deleted_sessions:
            self.sessions[session_id] = self.deleted_sessions.pop(session_id)
            self.save()

    def empty_bin(self):
        self.deleted_sessions = {}
        self.deleted_messages = []
        self.save()

    def toggle_pin(self, session_id):
        if session_id in self.sessions:
            self.sessions[session_id]["pinned"] = not self.sessions[session_id].get("pinned", False)
            self.save()

    def rename_session(self, session_id, new_name):
        if session_id in self.sessions:
            self.sessions[session_id]["title"] = new_name
            self.save()

    def merge_sessions(self, target_id, source_id):
        if target_id in self.sessions and source_id in self.sessions and target_id != source_id:
            self.sessions[target_id]["messages"].extend(self.sessions[source_id]["messages"])
            self.delete_session(source_id)
            self.save()

    def add_favorite(self, text):
        fav_id = str(uuid.uuid4())
        self.favorites.append({"id": fav_id, "text": text})
        self.save()
        return fav_id

    def update_favorite(self, fav_id, text):
        for f in self.favorites:
            if f["id"] == fav_id:
                f["text"] = text
                self.save()
                return True
        return False

    def delete_favorite(self, fav_id):
        self.favorites = [f for f in self.favorites if f["id"] != fav_id]
        self.save()

    def add_to_gallery(self, filepath):
        if filepath not in self.gallery:
            self.gallery.append(filepath)
            self.save()
