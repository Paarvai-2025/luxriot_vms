# app_controller.py

import json
import threading
import logging
from typing import List, Dict, Any, Optional
from filelock import FileLock

from singleton import SingletonMeta

# Configure logging
logger = logging.getLogger(__name__)


class AppController(metaclass=SingletonMeta):
    def __init__(self, config_file: str = 'config.json'):
        self.config_file = config_file
        self.file_lock = FileLock(f"{self.config_file}.lock")
        self._config_lock = threading.Lock()
        self.config: Dict[str, Any] = self.load_config()

    def load_config(self) -> Dict[str, Any]:
        """
        Loads the configuration from a JSON file.
        """
        try:
            with self.file_lock:
                with open(self.config_file, 'r') as f:
                    config = json.load(f)
            logger.debug("Configuration loaded.")
            if 'servers' not in config:
                config['servers'] = []
            return config
        except FileNotFoundError:
            logger.warning(
                "Config file not found. Starting with empty config.")
            return {'servers': []}
        except json.JSONDecodeError as e:
            logger.error(f"Error decoding JSON: {e}")
            return {'servers': []}

    def save_config(self):
        """
        Saves the current configuration to a JSON file.
        """
        try:
            with self.file_lock:
                with open(self.config_file, 'w') as f:
                    json.dump(self.config, f, indent=4)
            logger.debug("Configuration saved.")
        except (IOError, OSError) as e:
            logger.error(f"Error saving configuration: {e}")

    def add_server(self, server_data: Dict[str, Any]):
        """
        Adds a new server to the configuration.
        """
        with self._config_lock:
            servers = self.config.get('servers', [])
            if any(s.get('uid') == server_data.get('uid') for s in servers):
                logger.warning(
                    f"Server ID {server_data.get('uid')} already exists.")
                return
            servers.append(server_data)
            self.config['servers'] = servers  # Update the 'servers' list
            self.save_config()
            logger.debug(f"Server ID {server_data.get('uid')} added.")

    def update_server(self, uid: int, updated_data: Dict[str, Any]):
        """
        Updates an existing server in the configuration.
        """
        with self._config_lock:
            servers = self.config.get('servers', [])
            for server in servers:
                if server.get('uid') == uid:
                    server.update(updated_data)
                    self.save_config()
                    logger.debug(f"Server ID {uid} updated.")
                    return
            logger.warning(f"Server ID {uid} not found for update.")

    def get_servers(self) -> List[Dict[str, Any]]:
        """
        Retrieves all servers from the configuration.
        """
        with self._config_lock:
            servers = self.config.get('servers', [])
            return [server.copy() for server in servers]

    def get_server(self, uid: int) -> Optional[Dict[str, Any]]:
        """
        Retrieves a single server by its ID.
        """
        with self._config_lock:
            servers = self.config.get('servers', [])
            for server in servers:
                if server.get('uid') == uid:
                    logger.debug(f"Server ID {uid} retrieved.")
                    return server.copy()
            logger.warning(f"Server ID {uid} not found.")
            return None
