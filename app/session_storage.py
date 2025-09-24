import json
import os
import tempfile
import uuid
from datetime import datetime, timedelta
from typing import Dict, Any, Optional
import logging


class ServerSideSessionStorage:
    """
    Secure server-side session storage for sensitive medical data.
    Stores analysis results in temporary files instead of client cookies.
    """
    
    def __init__(self, storage_dir: str = None, expiry_hours: int = 24):
        self.storage_dir = storage_dir or os.path.join(tempfile.gettempdir(), 'lab_analyzer_sessions')
        self.expiry_hours = expiry_hours
        
        # Create storage directory if it doesn't exist
        os.makedirs(self.storage_dir, exist_ok=True)
        
        # Setup logging
        self.logger = logging.getLogger(__name__)
    
    def create_session(self, data: Dict[str, Any]) -> str:
        """
        Create a new session and store data server-side.
        Returns session ID to store in client cookie.
        """
        try:
            session_id = str(uuid.uuid4())
            session_data = {
                'data': data,
                'created_at': datetime.now().isoformat(),
                'expires_at': (datetime.now() + timedelta(hours=self.expiry_hours)).isoformat()
            }
            
            session_file = os.path.join(self.storage_dir, f"{session_id}.json")
            with open(session_file, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Created session {session_id}")
            return session_id
            
        except Exception as e:
            self.logger.error(f"Failed to create session: {e}")
            raise Exception(f"Session creation failed: {str(e)}")
    
    def get_session_data(self, session_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieve session data by ID.
        Returns None if session doesn't exist or has expired.
        """
        try:
            if not session_id:
                return None
                
            session_file = os.path.join(self.storage_dir, f"{session_id}.json")
            
            if not os.path.exists(session_file):
                return None
            
            with open(session_file, 'r', encoding='utf-8') as f:
                session_data = json.load(f)
            
            # Check if session has expired
            expires_at = datetime.fromisoformat(session_data['expires_at'])
            if datetime.now() > expires_at:
                self.delete_session(session_id)
                return None
            
            return session_data['data']
            
        except Exception as e:
            self.logger.error(f"Failed to retrieve session {session_id}: {e}")
            return None
    
    def update_session_data(self, session_id: str, data: Dict[str, Any]) -> bool:
        """
        Update existing session data.
        Returns True if successful, False otherwise.
        """
        try:
            session_file = os.path.join(self.storage_dir, f"{session_id}.json")
            
            if not os.path.exists(session_file):
                return False
            
            session_data = {
                'data': data,
                'created_at': datetime.now().isoformat(),
                'expires_at': (datetime.now() + timedelta(hours=self.expiry_hours)).isoformat()
            }
            
            with open(session_file, 'w', encoding='utf-8') as f:
                json.dump(session_data, f, indent=2, ensure_ascii=False)
            
            return True
            
        except Exception as e:
            self.logger.error(f"Failed to update session {session_id}: {e}")
            return False
    
    def delete_session(self, session_id: str) -> bool:
        """
        Delete a session file.
        Returns True if successful, False otherwise.
        """
        try:
            session_file = os.path.join(self.storage_dir, f"{session_id}.json")
            
            if os.path.exists(session_file):
                os.remove(session_file)
                self.logger.info(f"Deleted session {session_id}")
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Failed to delete session {session_id}: {e}")
            return False
    
    def cleanup_expired_sessions(self) -> int:
        """
        Clean up expired session files.
        Returns number of sessions cleaned up.
        """
        cleaned_count = 0
        try:
            now = datetime.now()
            
            for filename in os.listdir(self.storage_dir):
                if filename.endswith('.json'):
                    filepath = os.path.join(self.storage_dir, filename)
                    try:
                        with open(filepath, 'r', encoding='utf-8') as f:
                            session_data = json.load(f)
                        
                        expires_at = datetime.fromisoformat(session_data['expires_at'])
                        if now > expires_at:
                            os.remove(filepath)
                            cleaned_count += 1
                            
                    except (json.JSONDecodeError, KeyError, ValueError):
                        # Remove corrupted session files
                        os.remove(filepath)
                        cleaned_count += 1
            
            if cleaned_count > 0:
                self.logger.info(f"Cleaned up {cleaned_count} expired sessions")
                
        except Exception as e:
            self.logger.error(f"Session cleanup failed: {e}")
        
        return cleaned_count