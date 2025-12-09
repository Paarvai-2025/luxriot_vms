# Description: Utility functions for External Service module.

import json

from .security_utils import encrypt_password
from .security_utils import decrypt_password

import logging
from typing import List, Dict, Any, Optional

# Configure logging
# logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# def load_config() -> dict:
#     """ Reads the configuration file and returns the data as a dictionary. """
#     try:
#         with open('config.json', 'r') as f:
#             config = json.load(f)

#         host = config['host']
#         port = config['port']
#         username = config['username']
#         password = config['password']
#         service_id = config['service_id']

#         # Check if the required fields are present
#         if not host or not port or not service_id or not username or not password:
#             raise ValueError("Missing required fields in config file.")

#         config['password'] = decrypt_password(password)

#         return config
#     except Exception as e:
#         print(f"Error reading config file: {e}")
#         return None


# import json


def load_config(file_path: str = 'config.json') -> Optional[List[Dict[str, Any]]]:
    """
    Reads the configuration file and returns a list of server configurations.

    Args:
        file_path (str): Path to the configuration JSON file.

    Returns:
        Optional[List[Dict[str, Any]]]: List of server configurations if successful, else None.
    """
    try:
        with open(file_path, 'r') as f:
            config = json.load(f)
        logger.info(f"Successfully loaded configuration file: {file_path}")
    except FileNotFoundError:
        logger.error(f"Configuration file '{file_path}' not found.")
        return None
    except json.JSONDecodeError as json_err:
        logger.error(f"Error parsing JSON config file: {json_err}")
        return None
    except Exception as e:
        logger.error(f"Unexpected error reading config file: {e}")
        return None

    servers = config.get('servers', [])
    if not servers:
        logger.error("No servers found in config file.")
        return None

    processed_servers = []
    required_fields = {'uid', 'host', 'port','username', 'password', 'service_id'}

    for idx, server in enumerate(servers, start=1):
        logger.debug(f"Processing server {idx}: {server}")

        # Check for missing required fields
        missing_fields = required_fields - server.keys()
        if missing_fields:
            logger.warning(f"Server {idx} is missing fields: {missing_fields}. Skipping.")
            continue

        # Extract fields
        uid = server.get('uid')
        host = server.get('host')
        port = server.get('port')
        username = server.get('username')
        password = server.get('password')
        service_id = server.get('service_id')
        channels = server.get('channels', [])

        # Validate fields
        if not all([uid, host, port, username, password, service_id]):
            logger.warning(
                f"Server {uid} has empty required fields. Skipping.")
            continue

        # Decrypt password
        try:
            decrypted_password = decrypt_password(password)
            server['password'] = decrypted_password
            logger.debug(f"Decrypted password for server {uid}.")
        except Exception as decryption_error:
            logger.error(f"Failed to decrypt password for server {uid}: {decryption_error}. Skipping.")
            continue

        # Validate channels
        if channels:
            if not isinstance(channels, list):
                logger.warning(f"Channels for server {uid} should be a list. Skipping channels.")
                server['channels'] = []
            else:
                valid_channels = []
                for channel in channels:
                    if isinstance(channel, dict) and 'id' in channel and 'title' in channel:
                        valid_channels.append(channel)
                    else:
                        logger.warning(f"Invalid channel format in server {uid}: {channel}. Skipping channel.")
                server['channels'] = valid_channels

        # Add to processed servers
        processed_servers.append(server)
        logger.info(f"Successfully processed server {uid}.")

    if not processed_servers:
        logger.error("No valid server configurations found after processing.")
        return None

    return processed_servers


def save_config(config: dict):
    """ Saves the configuration data to the config file. """
    try:
        # Copy config to avoid modifying the original dictionary
        temp_config = config.copy()
        temp_config['password'] = encrypt_password(temp_config['password'])
        with open('config.json', 'w') as f:
            json.dump(temp_config, f)
    except Exception as e:
        print(f"Error saving config file: {e}")


def read_registration_data() -> dict:
    """ Reads the registration data file and returns the data as a dictionary. """
    try:
        with open('regdata.json', 'r') as f:
            registration_data = json.load(f)

        title = registration_data['title']
        search_criteria = registration_data['searchCriteria']

        # Check if the required fields are present
        if not title or not search_criteria:
            raise ValueError("Missing required fields in registration file.")

        return registration_data
    except Exception as e:
        print(f"Error reading registration file: {e}")
        return None


def send_chunk(sock, data):
    """
    Sends a single chunk data, followed by CRLF.
    """
    try:
        sock.sendall(data)
        sock.sendall(b"\r\n")
    except Exception as e:
        print(f"Error sending chunk: {e}")
        raise e
