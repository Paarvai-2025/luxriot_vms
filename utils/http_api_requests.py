import asyncio
import httpx
import ssl
import os

import hashlib

from urllib.parse import urlunparse, urlencode, quote, urlparse
from typing import Optional, Dict, Tuple, Union, TypedDict, Literal

import logging
logger = logging.getLogger(__name__)


class TargetEventObject(TypedDict):
    type: Literal['any']  # Restricts 'type' to the string 'any'
    title: str


def _build_digest_header(username: str, password: str, method: str, url: str, www_authenticate: str) -> str:
    """
    Builds a digest authentication header from WWW-Authenticate challenge.

    Args:
        username: Username for authentication
        password: Password for authentication
        method: HTTP method (GET, POST, etc.)
        url: Full URL of the request
        www_authenticate: WWW-Authenticate header from server

    Returns:
        str: Digest authentication header
    """
    # Parse WWW-Authenticate header
    auth_params = {}
    for item in www_authenticate.replace("Digest ", "").split(","):
        key, value = item.strip().split("=", 1)
        auth_params[key] = value.strip('"')

    # Generate cnonce
    cnonce = hashlib.md5(os.urandom(32)).hexdigest()[:32]
    nc = "00000001"

    # Get path from URL
    path = urlparse(url).path

    # Calculate HA1
    ha1 = hashlib.md5(
        f"{username}:{auth_params['realm']}:{password}".encode()).hexdigest()

    # Calculate HA2
    ha2 = hashlib.md5(f"{method}:{path}".encode()).hexdigest()

    # Calculate response
    response = hashlib.md5(
        f"{ha1}:{auth_params['nonce']}:{nc}:{cnonce}:{auth_params['qop']}:{ha2}".encode(
        )
    ).hexdigest()

    # Build authorization header with opaque if present
    auth_header_parts = [
        f'Digest username="{username}"',
        f'realm="{auth_params["realm"]}"',
        f'nonce="{auth_params["nonce"]}"',
        f'uri="{path}"',
        f'algorithm=MD5',
        f'qop={auth_params["qop"]}',
        f'nc={nc}',
        f'cnonce="{cnonce}"',
        f'response="{response}"'
    ]

    # Add opaque if it exists in the challenge
    if 'opaque' in auth_params:
        auth_header_parts.append(f'opaque="{auth_params["opaque"]}"')

    return ", ".join(auth_header_parts)


def construct_url(
    scheme: str,
    host: str,
    port: int,
    path: Optional[str] = "",
    query_params: Optional[Dict[str, str]] = None
) -> str:
    """
    Constructs a URL from its components.

    :param scheme: URL scheme specifier (e.g., 'http', 'https')
    :param host: Network location part (e.g., 'localhost')
    :param port: Port number (e.g., 8080)
    :param path: Hierarchical path (e.g., '/api/resource'). Defaults to empty string.
    :param query_params: Dictionary of query parameters. Defaults to None.
    :return: Constructed URL as a string
    """
    netloc = f"{host}:{port}"
    query = urlencode(query_params, quote_via=quote) if query_params else ""
    url = urlunparse((scheme, netloc, path, '', query, ''))
    return url


async def fetch_protected_resource(
    url: str,
    username: str,
    password: str,
    expected_statuses: Optional[list] = None,
    return_type: str = 'json'
) -> Optional[Union[dict, str, bytes]]:
    """
    Fetches a protected resource using Digest Authentication.

    Args:
        url (str): The URL to send the GET request to.
        username (str): Username for authentication.
        password (str): Password for authentication.
        expected_statuses (list, optional): Additional HTTP status codes to consider as successful.
                                            Defaults to None.
        return_type (str, optional): The type of response to return ('json', 'text', 'raw').
                                     Defaults to 'json'.

    Returns:
        Optional[Union[dict, str, bytes]]: The response data based on return_type, or None for 204 status.
    """
    if expected_statuses is None:
        expected_statuses = [200]

    async with httpx.AsyncClient(auth=httpx.DigestAuth(username, password)) as client:
        try:
            response = await client.get(url)
            if response.status_code in expected_statuses:
                if response.status_code == 204:
                    logger.debug("Received 204 No Content.")
                    return None
                if return_type == 'json':
                    return response.json()
                elif return_type == 'text':
                    return response.text
                elif return_type == 'raw':
                    return response.content
                else:
                    logger.error(
                        f"Invalid return_type specified: {return_type}")
                    return None
            else:
                response.raise_for_status()
        except httpx.RequestError as e:
            logger.warning(f"Request error while accessing {url}: {e}")
            return None
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error occurred: {e}")
            return None


# async def fetch_protected_resource_json(url, username, password) -> dict:
#     """Fetches a protected resource JSON using Digest Authentication. Returns the JSON data as a dictionary."""
#     async with httpx.AsyncClient(auth=httpx.DigestAuth(username, password)) as client:
#         try:
#             response = await client.get(url)
#             response.raise_for_status()
#             return response.json()
#         except httpx.RequestError as e:
#             logger.warning(f"Error requesting API info: {e}")
#             return {}
#         except httpx.HTTPStatusError as e:
#             logger.error(f"HTTP error occurred: {e}")
#             return {}


async def api_get_server_info(scheme: str, host: str, port: int) -> dict:
    """Requests JSON data from the API /info endpoint. Returns the JSON data as a dictionary."""
    url = construct_url(scheme, host, port, '/info')
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(url)
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            logger.warning(f"Error requesting API info: {e}")
            return {}
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error occurred: {e}")
            return {}


async def api_is_external_service_registered(scheme: str, host: str, port: int, username: str, password: str, service_id: int) -> dict:
    """Requests JSON data from the API /clientApi/externalServices/isExternalServiceRegistered endpoint using Digest Authentication. Returns the JSON data as a dictionary."""
    url = construct_url(
        scheme, host, port, f'/clientApi/externalServices/isExternalServiceRegistered?id={service_id}')
    try:
        return await fetch_protected_resource(url, username, password)
    except Exception as e:
        logger.error(f"Error requesting external service info: {e}")
        return {}


async def api_add_target_channel_to_external_service(scheme: str, host: str, port: int, username: str, password: str, service_id: int, target_id: int) -> dict:
    """Requests JSON data from the API /clientApi/externalServices/:externalServiceId/addTarget?targetId=:targetId endpoint using Digest Authentication. Returns the JSON data as a dictionary."""
    url = construct_url(scheme, host, port, f'/clientApi/externalServices/{service_id}/addTarget', {'targetId': target_id})
    try:
        await fetch_protected_resource(url, username, password, expected_statuses=[200, 204], return_type='text')
        return {}
    except Exception as e:
        logger.error(f"Error adding target channel to server: {e}")
        return {}


async def api_add_target_event_to_external_service(scheme: str, host: str, port: int, username: str, password: str, service_id: int, event_props: TargetEventObject) -> dict:
    url = construct_url(
        scheme, host, port, f'/clientApi/externalServices/{service_id}/addTargetEvent', event_props)
    try:
        await fetch_protected_resource(url, username, password, expected_statuses=[200, 204], return_type='text')
        return {}
    except Exception as e:
        logger.error(f"Error adding target event to server: {e}")
        return {}


async def api_connect_external_service(scheme: str, host: str, port: int, username: str, password: str, service_id: int) -> dict:
    """Requests JSON data from the API /clientApi/externalServices/:externalServiceId/connectExternalService endpoint using Digest Authentication. Returns the JSON data as a dictionary."""
    url = construct_url(
        scheme, host, port, f'/clientApi/externalServices/{service_id}/connectExternalService')
    try:
        return await fetch_protected_resource(url, username, password)
    except Exception as e:
        logger.error(f"Error requesting external service info: {e}")
        return {}


async def api_register_external_service(scheme: str, host: str, port: int, username: str, password: str, registration_data: dict) -> dict:
    """Requests JSON data from the API /clientApi/externalServices/registerExternalService endpoint using Digest Authentication. Returns the JSON data as a dictionary."""

    url = construct_url(scheme, host, port,'/clientApi/externalServices/registerExternalService')
    headers = {
        'Content-Type': 'application/json',
        'X-Known-Type': '{3fe8cfed-2a3d-4298-ad0a-c6c2b7717f70}'
    }

    async with httpx.AsyncClient(auth=httpx.DigestAuth(username, password)) as client:
        try:
            response = await client.post(url, json=registration_data, headers=headers)
            response.raise_for_status()
            return response.json()
        except httpx.RequestError as e:
            logger.error(f"Error requesting API info: {e}")
            return {}
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error occurred: {e}")
            return {}


async def api_push_external_service_events(
    scheme: str,
    host: str,
    port: int,
    service_id: int,
    push_token: str,
    boundary: str = 'eventBoundary'
) -> Optional[Tuple[asyncio.StreamReader, asyncio.StreamWriter]]:
    """
    Establishes a connection to the external service and sends HTTP POST headers with chunked transfer encoding.

    Supports both HTTP and HTTPS schemes.

    :param scheme: URL scheme ('http' or 'https')
    :param host: Hostname or IP address of the external service
    :param port: Port number of the external service
    :param service_id: Identifier for the external service
    :param push_token: Token for authentication
    :param boundary: Boundary string for multipart/mixed content
    :return: Tuple of (StreamReader, StreamWriter) if successful, else None
    """
    if scheme not in ('http', 'https'):
        logger.error(f"Unsupported URL scheme: {scheme}")
        return None

    endpoint = f'/clientApi/externalServices/{service_id}/pushExternalServiceEvents?token={push_token}'

    ssl_context: Optional[ssl.SSLContext] = None
    if scheme == 'https':
        ssl_context = ssl.create_default_context()

    try:
        reader, writer = await asyncio.open_connection(host, port, ssl=ssl_context)
        logger.debug(f"Connected to {host}:{port} over {scheme.upper()}.")

    except Exception as e:
        logger.error(f"Failed to connect to {host}:{port} - {e}")
        return None

    # Prepare HTTP POST request headers with chunked transfer encoding
    headers = (
        f"POST {endpoint} HTTP/1.1\r\n"
        f"Content-Type: multipart/mixed; boundary={boundary}\r\n"
        f"User-Agent: PythonClient/1.0\r\n"
        f"Accept: */*\r\n"
        f"Host: {host}:{port}\r\n"
        f"Accept-Encoding: gzip, deflate\r\n"
        f"Connection: keep-alive\r\n"
        f"Transfer-Encoding: chunked\r\n\r\n"
    )

    try:
        writer.write(headers.encode('utf-8'))
        await writer.drain()
        logger.debug("Sent HTTP headers.")
        return reader, writer
    except Exception as e:
        logger.error(f"Failed to send headers - {e}")
        writer.close()
        await writer.wait_closed()
        return None

# in the future split this function into two functions, one for the general long-lived connection with Digest auth, so it can be used in other places and another for the specific API call to retrieve search requests using the connection


# async def api_retrieve_external_service_search_requests(
#     scheme: str,
#     host: str,
#     port: int,
#     service_id: int,
#     notification_token: str,
#     username: str,
#     password: str,
#     boundary: str = 'searchRequestBoundary'
# ) -> Optional[Tuple[asyncio.StreamReader, asyncio.StreamWriter]]:
#     """
#     Establishes a long-lived GET connection to retrieve search requests using httpx's DigestAuth.
#     """
#     url = construct_url(
#         scheme=scheme,
#         host=host,
#         port=port,
#         path=f'/clientApi/externalServices/{service_id}/retrieveExternalServiceSearchRequests',
#         query_params={'token': notification_token}
#     )

#     logger.debug(f"Connecting to: {url}")

#     # First get auth parameters with httpx
#     try:
#         async with httpx.AsyncClient() as client:
#             # Make initial request to get WWW-Authenticate header
#             response = await client.get(url)
#             if response.status_code != 401:
#                 logger.error(
#                     f"Expected 401 response, got {response.status_code}")
#                 return None

#             www_authenticate = response.headers.get('www-authenticate')
#             if not www_authenticate:
#                 logger.error("No WWW-Authenticate header found")
#                 return None

#         # Now establish direct connection with authentication
#         ssl_context = None
#         if scheme == 'https':
#             ssl_context = ssl.create_default_context()

#         reader, writer = await asyncio.open_connection(host, port, ssl=ssl_context)

#         # Build auth header
#         auth_header = _build_digest_header(
#             username=username,
#             password=password,
#             method='GET',
#             url=url,
#             www_authenticate=www_authenticate
#         )

#         # Prepare headers
#         headers = (
#             f"GET {urlparse(url).path}?token={notification_token} HTTP/1.1\r\n"
#             f"Host: {host}:{port}\r\n"
#             f"Authorization: {auth_header}\r\n"
#             f"Accept: multipart/mixed; boundary={boundary}\r\n"
#             f"Connection: keep-alive\r\n"
#             f"Cache-Control: no-cache\r\n"
#             f"Pragma: no-cache\r\n"
#             f"User-Agent: PythonClient/1.0\r\n"
#             "\r\n"
#         )

#         # Send request
#         writer.write(headers.encode('utf-8'))
#         await writer.drain()

#         # Read response status
#         status_line = await reader.readline()
#         if not b"200" in status_line:
#             logger.error(f"Unexpected status: {status_line.decode()}")
#             writer.close()
#             await writer.wait_closed()
#             return None

#         # Skip headers until empty line
#         while True:
#             line = await reader.readline()
#             if line == b'\r\n':
#                 break
#             if not line:
#                 logger.error("Connection closed while reading headers")
#                 writer.close()
#                 await writer.wait_closed()
#                 return None

#         logger.info("Successfully established search requests connection")
#         return reader, writer

#     except Exception as e:
#         logger.error(f"Error establishing connection: {e}")
#         if 'writer' in locals():
#             writer.close()
#             await writer.wait_closed()
#         return None


async def establish_long_lived_digest_connection(
    scheme: str,
    host: str,
    port: int,
    path: str,
    username: str,
    password: str,
    query_params: Optional[Dict[str, str]] = None,
    headers: Optional[Dict[str, str]] = None
) -> Optional[Tuple[asyncio.StreamReader, asyncio.StreamWriter]]:
    """
    Establishes a long-lived connection with digest authentication.

    Args:
        scheme (str): URL scheme ('http' or 'https')
        host (str): Hostname or IP address
        port (int): Port number
        path (str): URL path
        username (str): Username for digest authentication
        password (str): Password for digest authentication
        query_params (Optional[Dict[str, str]]): Query parameters for the URL
        headers (Optional[Dict[str, str]]): Additional HTTP headers

    Returns:
        Optional[Tuple[asyncio.StreamReader, asyncio.StreamWriter]]: Connection tuple if successful
    """
    url = construct_url(scheme, host, port, path, query_params)
    logger.debug(f"Establishing long-lived connection to: {url}")

    try:
        # Get authentication challenge
        async with httpx.AsyncClient() as client:
            response = await client.get(url)
            if response.status_code != 401:
                logger.error(
                    f"Expected 401 response, got {response.status_code}")
                return None

            www_authenticate = response.headers.get('www-authenticate')
            if not www_authenticate:
                logger.error("No WWW-Authenticate header found")
                return None

        # Establish connection
        ssl_context = ssl.create_default_context() if scheme == 'https' else None
        reader, writer = await asyncio.open_connection(host, port, ssl=ssl_context)

        # Build auth header
        auth_header = _build_digest_header(
            username=username,
            password=password,
            method='GET',
            url=url,
            www_authenticate=www_authenticate
        )

        # Prepare base headers
        base_headers = {
            'Host': f"{host}:{port}",
            'Authorization': auth_header,
            'Connection': 'keep-alive',
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache',
            'User-Agent': 'PythonClient/1.0'
        }

        # Merge with additional headers
        if headers:
            base_headers.update(headers)

        # Construct headers string
        headers_str = "\r\n".join([
            f"GET {urlparse(url).path}{'?' + urlencode(query_params) if query_params else ''} HTTP/1.1",
            *[f"{k}: {v}" for k, v in base_headers.items()],
            "",
            ""
        ])

        # Send request
        writer.write(headers_str.encode('utf-8'))
        await writer.drain()

        # Verify response
        status_line = await reader.readline()
        if not b"200" in status_line:
            logger.error(f"Unexpected status: {status_line.decode()}")
            writer.close()
            await writer.wait_closed()
            return None

        # Skip headers
        while True:
            line = await reader.readline()
            if line == b'\r\n':
                break
            if not line:
                logger.error("Connection closed while reading headers")
                writer.close()
                await writer.wait_closed()
                return None

        logger.info(f"Successfully established connection to {url}")
        return reader, writer

    except Exception as e:
        logger.error(f"Error establishing connection: {e}")
        if 'writer' in locals():
            writer.close()
            await writer.wait_closed()
        return None


async def api_retrieve_external_service_search_requests(
    scheme: str,
    host: str,
    port: int,
    service_id: int,
    notification_token: str,
    username: str,
    password: str,
    boundary: str = 'searchRequestBoundary'
) -> Optional[Tuple[asyncio.StreamReader, asyncio.StreamWriter]]:
    """
    Establishes a long-lived GET connection to retrieve search requests using digest authentication.
    """
    path = f'/clientApi/externalServices/{service_id}/retrieveExternalServiceSearchRequests'
    query_params = {'token': notification_token}
    headers = {'Accept': f'multipart/mixed; boundary={boundary}'}

    return await establish_long_lived_digest_connection(
        scheme=scheme,
        host=host,
        port=port,
        path=path,
        username=username,
        password=password,
        query_params=query_params,
        headers=headers
    )
