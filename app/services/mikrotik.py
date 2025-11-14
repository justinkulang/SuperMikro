"""
Mikrotik Router Service
Handles all communication with Mikrotik routers via API
"""

import librouteros
from librouteros.exceptions import TrapError, LibRouterosError
import socket
import logging
from typing import Optional, Dict, List, Tuple, Any
from flask import g

from app.utils.errors import MikrotikConnectionError
from app.config import MikrotikConfig

logger = logging.getLogger(__name__)


class MikrotikService:
    """Service for interacting with Mikrotik routers"""
    
    def __init__(self, config: MikrotikConfig):
        self.config = config
        self._connection = None
    
    def get_api(self):
        """Get or create Mikrotik API connection (per-request)"""
        if 'mikrotik_api' not in g:
            logger.debug("Creating new Mikrotik API connection")
            mikrotik_config = self.config.get_mikrotik_config()
            
            host = mikrotik_config['host']
            port = mikrotik_config['port']
            username = mikrotik_config['username']
            password = mikrotik_config['password']
            use_ssl = mikrotik_config.get('use_ssl', False)
            
            try:
                logger.info(f"Connecting to Mikrotik: {host}:{port} (SSL: {use_ssl})")
                g.mikrotik_connection = librouteros.connect(
                    host=host,
                    username=username,
                    password=password,
                    port=port,
                    ssl=use_ssl,
                    timeout=10
                )
                g.mikrotik_api = g.mikrotik_connection
                logger.info("Mikrotik connection established successfully")
            except (LibRouterosError, TrapError, socket.error, ConnectionRefusedError, OSError) as e:
                logger.error(f"Mikrotik connection failed: {e}")
                g.mikrotik_api = None
                raise MikrotikConnectionError(f"Failed to connect to Mikrotik router: {str(e)}")
        
        return g.mikrotik_api
    
    def close_connection(self):
        """Close the Mikrotik API connection"""
        if 'mikrotik_connection' in g:
            try:
                g.mikrotik_connection.close()
                logger.debug("Mikrotik connection closed")
            except Exception as e:
                logger.error(f"Error closing Mikrotik connection: {e}")
            finally:
                g.pop('mikrotik_api', None)
                g.pop('mikrotik_connection', None)
    
    def test_connection(self) -> Tuple[bool, str]:
        """Test connection to Mikrotik router"""
        try:
            api = self.get_api()
            # Try to get system identity as a connection test
            identity = list(api.path('system', 'identity'))
            return True, "Connection successful"
        except MikrotikConnectionError as e:
            return False, str(e)
        except Exception as e:
            logger.error(f"Connection test failed: {e}")
            return False, f"Connection test failed: {str(e)}"
    
    # User Management Methods
    
    def get_all_users(self) -> List[Dict[str, Any]]:
        """Get all hotspot users"""
        try:
            api = self.get_api()
            users = list(api.path('ip', 'hotspot', 'user'))
            return [dict(user) for user in users]
        except Exception as e:
            logger.error(f"Error fetching users: {e}")
            raise
    
    def get_user_by_name(self, username: str) -> Optional[Dict[str, Any]]:
        """Get a specific user by username"""
        try:
            api = self.get_api()
            users = list(api.path('ip', 'hotspot', 'user').select('.id', 'name', 'password', 'profile')
                        .where(name=username))
            return dict(users[0]) if users else None
        except Exception as e:
            logger.error(f"Error fetching user {username}: {e}")
            return None
    
    def create_user(self, user_data: Dict[str, Any]) -> Tuple[bool, str]:
        """Create a new hotspot user"""
        try:
            api = self.get_api()
            api.path('ip', 'hotspot', 'user').add(**user_data)
            logger.info(f"User created: {user_data.get('name')}")
            return True, "User created successfully"
        except TrapError as e:
            error_msg = str(e)
            logger.error(f"Error creating user: {error_msg}")
            return False, error_msg
        except Exception as e:
            logger.error(f"Unexpected error creating user: {e}")
            return False, str(e)
    
    def update_user(self, user_id: str, user_data: Dict[str, Any]) -> Tuple[bool, str]:
        """Update an existing user"""
        try:
            api = self.get_api()
            api.path('ip', 'hotspot', 'user').update(**{'.id': user_id, **user_data})
            logger.info(f"User updated: {user_id}")
            return True, "User updated successfully"
        except TrapError as e:
            error_msg = str(e)
            logger.error(f"Error updating user: {error_msg}")
            return False, error_msg
        except Exception as e:
            logger.error(f"Unexpected error updating user: {e}")
            return False, str(e)
    
    def delete_user(self, user_id: str) -> Tuple[bool, str]:
        """Delete a user"""
        try:
            api = self.get_api()
            api.path('ip', 'hotspot', 'user').remove(user_id)
            logger.info(f"User deleted: {user_id}")
            return True, "User deleted successfully"
        except TrapError as e:
            error_msg = str(e)
            logger.error(f"Error deleting user: {error_msg}")
            return False, error_msg
        except Exception as e:
            logger.error(f"Unexpected error deleting user: {e}")
            return False, str(e)
    
    def bulk_delete_users(self, user_ids: List[str]) -> Tuple[int, int]:
        """Delete multiple users"""
        success_count = 0
        failed_count = 0
        
        for user_id in user_ids:
            success, _ = self.delete_user(user_id)
            if success:
                success_count += 1
            else:
                failed_count += 1
        
        return success_count, failed_count
    
    def enable_user(self, user_id: str) -> Tuple[bool, str]:
        """Enable a user"""
        return self.update_user(user_id, {'disabled': 'no'})
    
    def disable_user(self, user_id: str) -> Tuple[bool, str]:
        """Disable a user"""
        return self.update_user(user_id, {'disabled': 'yes'})
    
    # Session Management Methods
    
    def get_active_sessions(self) -> List[Dict[str, Any]]:
        """Get all active hotspot sessions"""
        try:
            api = self.get_api()
            sessions = list(api.path('ip', 'hotspot', 'active'))
            return [dict(session) for session in sessions]
        except Exception as e:
            logger.error(f"Error fetching active sessions: {e}")
            raise
    
    def disconnect_session(self, session_id: str) -> Tuple[bool, str]:
        """Disconnect an active session"""
        try:
            api = self.get_api()
            api.path('ip', 'hotspot', 'active').remove(session_id)
            logger.info(f"Session disconnected: {session_id}")
            return True, "Session disconnected successfully"
        except Exception as e:
            logger.error(f"Error disconnecting session: {e}")
            return False, str(e)
    
    # Profile Management Methods
    
    def get_all_profiles(self) -> List[Dict[str, Any]]:
        """Get all hotspot profiles"""
        try:
            api = self.get_api()
            profiles = list(api.path('ip', 'hotspot', 'user', 'profile'))
            return [dict(profile) for profile in profiles]
        except Exception as e:
            logger.error(f"Error fetching profiles: {e}")
            raise
    
    def create_profile(self, profile_data: Dict[str, Any]) -> Tuple[bool, str]:
        """Create a new hotspot profile"""
        try:
            api = self.get_api()
            api.path('ip', 'hotspot', 'user', 'profile').add(**profile_data)
            logger.info(f"Profile created: {profile_data.get('name')}")
            return True, "Profile created successfully"
        except Exception as e:
            logger.error(f"Error creating profile: {e}")
            return False, str(e)
    
    # Session Methods
    
    def get_active_sessions(self) -> List[Dict[str, Any]]:
        """Get all active hotspot sessions"""
        try:
            api = self.get_api()
            sessions = list(api.path('ip', 'hotspot', 'active'))
            return [dict(session) for session in sessions]
        except Exception as e:
            logger.error(f"Error fetching active sessions: {e}")
            return []
    
    # Statistics Methods
    
    def get_user_count(self) -> int:
        """Get total number of users"""
        try:
            users = self.get_all_users()
            return len(users)
        except Exception:
            return 0
    
    def get_active_session_count(self) -> int:
        """Get number of active sessions"""
        try:
            sessions = self.get_active_sessions()
            return len(sessions)
        except Exception:
            return 0
    
    def get_system_resources(self) -> Dict[str, Any]:
        """Get system resource information"""
        try:
            api = self.get_api()
            logger.info("Fetching system resources from Mikrotik...")
            resources = list(api.path('system', 'resource'))
            logger.info(f"System resources fetched: {len(resources)} items")
            if resources:
                resource_dict = dict(resources[0])
                logger.info(f"System resource data: {resource_dict}")
                return resource_dict
            else:
                logger.warning("No system resources returned from Mikrotik")
                return {}
        except Exception as e:
            logger.error(f"Error fetching system resources: {e}", exc_info=True)
            return {}


# Global service instance (will be initialized with config)
_mikrotik_service: Optional[MikrotikService] = None


def get_mikrotik_service() -> MikrotikService:
    """Get the global Mikrotik service instance"""
    global _mikrotik_service
    if _mikrotik_service is None:
        config = MikrotikConfig()
        _mikrotik_service = MikrotikService(config)
    return _mikrotik_service


def init_mikrotik_service(config: MikrotikConfig):
    """Initialize the Mikrotik service with configuration"""
    global _mikrotik_service
    _mikrotik_service = MikrotikService(config)
