# # from typing import TypedDict, Literal
# from utils.http_api_requests import TargetEventObject
# import asyncio
# import json
# import time
# import logging
# from utils import encrypt_password, decrypt_password

# from utils.es_dataclasses import EsEvent

# from utils.http_api_requests import api_push_external_service_events
# from utils.http_api_requests import api_retrieve_external_service_search_requests
# from utils.http_api_requests import api_get_server_info
# from utils.http_api_requests import api_is_external_service_registered
# from utils.http_api_requests import api_connect_external_service
# from utils.http_api_requests import api_register_external_service
# from utils.http_api_requests import api_add_target_channel_to_external_service
# from utils.http_api_requests import api_add_target_event_to_external_service

# # from utils import generate_event_object


# from pyee.asyncio import AsyncIOEventEmitter

# logger = logging.getLogger(__name__)


# class ExternalService:
#     def __init__(self, controller, db, server_uid, registration_data):

#         self.controller = controller  # App controller
#         self.db = db  # Database controller
#         self.uid = server_uid  # Server UID

#         self.config = self.controller.get_server(self.uid)
#         self.scheme = self.config['scheme']
#         self.host = self.config['host']
#         self.port = self.config['port']
#         self.username: str = self.config['username']
#         self.password: str = decrypt_password(self.config['password'])
#         self.service_id: int = self.config.get('service_id')
#         self.channels = self.config.get('channels', [])

#         self.event_writer = None

#         logger.info(
#             f'\nExternal service initialized with config: {self.config}')
#         logger.info('\nUsername: %s', self.username)
#         logger.info('Password: %s', self.password)
#         logger.info('Service ID: %s', self.service_id)
#         logger.info('Scheme: %s', self.scheme)
#         logger.info('Host: %s', self.host)
#         logger.info('Port: %s', self.port)

#         # Check if channels list contains valid channel objects with 'id' and 'title' keys or is empty
#         if self.channels:
#             valid_channels = []
#             for channel in self.channels:
#                 if isinstance(channel, dict) and 'id' in channel and 'title' in channel:
#                     valid_channels.append(channel)
#                 else:
#                     print(f"Invalid channel format in config: {
#                           channel}. Skipping channel.")
#             self.channels = valid_channels
#         else:
#             print('No channels defined in config.')

#         self.registration_data = registration_data

#         # add empty string properties like push_token and notification_token that will be defined later
#         self.push_token = ''
#         self.notification_token = ''

#         default_target_event_object: TargetEventObject = {
#             'type': '_evt_any',
#             'title': 'Any Received Event',
#         }

#         self.events = [default_target_event_object]
#         self.boundary = 'eventBoundary'

#         self.es_event_handler = "es_event_handler"

#         # Create an event emitter
#         self.emitter = AsyncIOEventEmitter()
#         self._setup_event_handlers()

#     # Method to define event listeners

#     def _setup_event_handlers(self):
#         self.emitter.on(self.es_event_handler, self.push_event)

#     async def is_service_registered(self):
#         """ Check if the external service is already registered with the server. """
#         logger.info(f'Class Checking if external service is registered for ID: {
#             self.service_id}')
#         return await api_is_external_service_registered(
#             self.scheme, self.host, self.port, self.username, self.password, self.service_id)

#     async def register_service(self):
#         """ Register the external service with the server. """
#         logger.info('Registering external service...')
#         self.service_id = await api_register_external_service(
#             self.scheme, self.host, self.port, self.username, self.password, self.registration_data)
#         return self.service_id

#     def push_new_target_event_object(self, event_object: TargetEventObject):
#         self.events.append(event_object)
#         logger.debug(f"Added new target event object: {event_object}")

#     def remove_target_event_object(self, event_object: TargetEventObject):
#         self.events.remove(event_object)
#         logger.debug(f"Removed target event object: {event_object}")

#     async def connect_service(self):
#         """ Connect to the external service. """
#         # example of data returned: {'title': 'Python Sample Service', 'pushToken': 'HogNzIlNb1jREo0e', 'notificationToken': '0uBZWycWUXVFldZD', 'targets': [], 'events': [], 'version': 281603825729621, 'versionText': '1.30.0.85', 'serverVersion': 1}
#         logger.info('Connecting to external service...')
#         connection_status = await api_connect_external_service(
#             self.scheme, self.host, self.port, self.username, self.password, self.service_id)
#         logger.info(f'Connection status: {connection_status}')
#         self.push_token = connection_status.get('pushToken')
#         self.notification_token = connection_status.get('notificationToken')
#         self.targets = connection_status.get('targets', [])
#         self.events = connection_status.get('events', [])
#         logger.info(f'Push token: {self.push_token}')
#         logger.info(f'Notification token: {self.notification_token}')
#         return connection_status

#     async def add_target_channel_to_server(self, target_id):
#         """ Add a target to the external service. """
#         logger.info('Adding target to external service...')
#         return await api_add_target_channel_to_external_service(
#             self.scheme, self.host, self.port, self.username, self.password, self.service_id, target_id)

#     async def add_target_channels_to_server(self):
#         """ Add existing channels as targets to the external service. """
#         logger.info('Adding target channels to server...')
#         if not self.channels:
#             logger.info(
#                 'No channels defined. Skipping adding target channels.')
#             return
#         for channel in self.channels:
#             target_id = channel.get('id')
#             await self.add_target_channel_to_server(target_id)
#             logger.debug(f"Added target channel {
#                          target_id} to external service.")

#     async def add_target_event_to_server(self, event_object: TargetEventObject):
#         """ Add a target event to the external service. """
#         logger.debug('Adding target event to external service...')
#         return await api_add_target_event_to_external_service(
#             self.scheme, self.host, self.port, self.username, self.password, self.service_id, event_object)

#     async def add_target_events_to_server(self):
#         """ Add existing events as targets to the external service. """
#         logger.debug('Adding terget events to server...')
#         if not self.events:
#             logger.debug(
#                 'No events defined. Skipping adding target events.')
#             return
#         for event in self.events:
#             await self.add_target_event_to_server(event)
#             logger.debug(f"Added target event {event} to external service.")

#     async def initialize_push_external_service_events_connection(self):
#         """ Initialize the push connection to the external service. """
#         logger.info('Initializing push connection...')
#         reader, writer = await api_push_external_service_events(
#             self.scheme,
#             self.host,
#             self.port,
#             self.service_id,
#             self.push_token,
#             self.boundary
#         )
#         self.event_writer = writer

#         # Send the initial boundary to indicate the start of multipart data
#         await self.send_chunk(f"--{self.boundary}\r\n".encode('utf-8'))
#         logger.debug("Sent initial boundary.")
#         logger.info('Push connection initialized.')

#     async def initialize_search_requests_connection(self):
#         logger.info('Initializing search requests connection...')
#         logger.info('Service ID: %s', self.service_id)
#         logger.info('Notification Token: %s', self.notification_token)
#         logger.info('Host: %s', self.host)
#         logger.info('Port: %s', self.port)

#         conn = await api_retrieve_external_service_search_requests(
#             scheme=self.scheme,
#             host=self.host,
#             port=self.port,
#             service_id=self.service_id,
#             notification_token=self.notification_token,
#             username=self.username,
#             password=self.password
#         )

#         if not conn:
#             logger.error("Failed to establish search requests connection")
#             return

#         reader, writer = conn

#         # Read the response to console line by line

#         try:
#             # Read the HTTP response headers
#             while True:
#                 line = await reader.readline()
#                 if line == b'\r\n' or not line:  # Empty line indicates end of headers
#                     break

#             buffer = b''
#             boundary = b'--searchRequestBoundary'

#             while True:  # Continuous reading loop
#                 chunk = await reader.read(8192)  # Read in chunks
#                 if not chunk:
#                     break

#                 buffer += chunk

#                 print(buffer)

#                 # Process complete messages in buffer
#                 while boundary in buffer:
#                     # Split at boundary
#                     parts = buffer.split(boundary, 1)
#                     if len(parts) < 2:
#                         break

#                     message, buffer = parts

#                     # Skip empty messages and strip MIME headers
#                     message = message.strip()
#                     if not message or message.startswith(b'\r\n'):
#                         continue

#                     # Find the start of JSON content
#                     json_start = message.find(b'{')
#                     if json_start != -1:
#                         try:
#                             json_str = message[json_start:].decode('utf-8')
#                             search_request = json.loads(json_str)

#                             # Pretty print the search request
#                             logger.info("Received Search Request:")
#                             logger.info(json.dumps(search_request, indent=2))

#                             # Handle different request types
#                             if search_request.get('type') == 1:
#                                 logger.info("Search Request received:")
#                                 logger.info(
#                                     f"  Cookie: {search_request['request']['cookie']}")
#                                 logger.info(
#                                     f"  Time Range: {search_request['request']['from']} - {search_request['request']['till']}")
#                                 logger.info(
#                                     f"  Criteria: {search_request['request']['criteria']}")
#                             elif search_request.get('type') == 2:
#                                 logger.info(
#                                     f"Search Request cancelled for cookie: {search_request['request']['cookie']}")

#                         except json.JSONDecodeError as e:
#                             logger.error(f"Failed to parse JSON: {e}")
#                         except Exception as e:
#                             logger.error(
#                                 f"Error processing search request: {e}")

#         except asyncio.CancelledError:
#             logger.info("Search requests connection cancelled")
#         except Exception as e:
#             logger.error(f"Error in search requests connection: {e}")
#         finally:
#             writer.close()
#             await writer.wait_closed()
#             logger.info("Search requests connection closed")

#     def trigger_external_service_event(self, external_service_event: EsEvent):

#         event_data = external_service_event.to_dict()

#         self.emitter.emit(self.es_event_handler, event_data)

#     async def handle_service_registration(self):
#         # Check if the service is registered
#         is_registered = await self.is_service_registered()
#         if not is_registered:
#             logger.debug('Service not registered. Registering...')
#             self.service_id = await self.register_service()
#             logger.debug(f'Service registered with ID: {self.service_id}')
#             # Update the server config with the new service ID
#             self.controller.update_server(
#                 self.uid, {'service_id': self.service_id})
#             logger.debug(f'Server config updated with new service ID: {
#                 self.service_id}')
#         else:
#             logger.debug('Service already registered with ID:',
#                          self.service_id)

#     async def connect(self):
#         # Handle service registration
#         await self.handle_service_registration()

#         # Add existing channels as targets
#         await self.add_target_channels_to_server()

#         # Add existing events as targets
#         await self.add_target_events_to_server()

#         # Connect to the service
#         await self.connect_service()

#         # Initialize the push connection
#         # self.push_task = asyncio.create_task(
#         await self.initialize_push_external_service_events_connection()
#         # )
#         # logger.info("Push connection initialized in background")

#         # Initialize the search requests connection
#         # Create a background task for search requests connection
#         self.search_requests_task = asyncio.create_task(
#             self.initialize_search_requests_connection()
#         )
#         logger.info("Search requests connection initialized in background")

#     async def send_chunk(self, data):
#         """
#         Sends a single chunk data, followed by CRLF.
#         """
#         try:
#             self.event_writer.write(data)
#             self.event_writer.write(b"\r\n")
#         except Exception as e:
#             logger.error(f"Error sending chunk: {e}")
#             raise e

#     async def push_event(self, event_data):
#         logger.debug(f'Pushing event data: {event_data}')
#         # print(f"Pushing event data: {event_data}")
#         # Create multipart part for the event0
#         part = (
#             f'{json.dumps(event_data)}\r\n--{self.boundary}\r\n'
#         ).encode('utf-8')

#         # Send the multipart part as a chunk
#         await self.send_chunk(part)
#         # print(f"Sent event {event_with_time['eventData']} with timestamp {event_with_time['time']}")
#         logger.debug(f'Sent event data: {part}\r\n')



##################### updated code #######################

# from typing import TypedDict, Literal
from utils.http_api_requests import TargetEventObject
import asyncio
import json
import time
import logging
from utils import encrypt_password, decrypt_password

from utils.es_dataclasses import EsEvent

from utils.http_api_requests import (
    api_push_external_service_events,
    api_retrieve_external_service_search_requests,
    api_get_server_info,
    api_is_external_service_registered,
    api_connect_external_service,
    api_register_external_service,
    api_add_target_channel_to_external_service,
    api_add_target_event_to_external_service
)

from pyee.asyncio import AsyncIOEventEmitter

logger = logging.getLogger(__name__)


class ExternalService:
    def __init__(self, controller, db, server_uid, registration_data):

        self.controller = controller
        self.db = db
        self.uid = server_uid

        self.config = self.controller.get_server(self.uid)
        self.scheme = self.config['scheme']
        self.host = self.config['host']
        self.port = self.config['port']
        self.username: str = self.config['username']
        self.password: str = decrypt_password(self.config['password'])
        self.service_id: int = self.config.get('service_id')
        self.channels = self.config.get('channels', [])

        self.event_writer = None

        logger.info(f"\nExternal service initialized with config: {self.config}")
        logger.info("\nUsername: %s", self.username)
        logger.info("Password: %s", self.password)
        logger.info("Service ID: %s", self.service_id)
        logger.info("Scheme: %s", self.scheme)
        logger.info("Host: %s", self.host)
        logger.info("Port: %s", self.port)

        # Validate channels
        if self.channels:
            valid_channels = []
            for channel in self.channels:
                if isinstance(channel, dict) and 'id' in channel and 'title' in channel:
                    valid_channels.append(channel)
                else:
                    print(f"Invalid channel format in config: {channel}. Skipping channel.")
            self.channels = valid_channels
        else:
            print("No channels defined in config.")

        self.registration_data = registration_data
        self.push_token = ''
        self.notification_token = ''

        default_target_event_object: TargetEventObject = {
            'type': '_evt_any',
            'title': 'Any Received Event',
        }

        self.events = [default_target_event_object]
        self.boundary = 'eventBoundary'

        self.es_event_handler = "es_event_handler"

        self.emitter = AsyncIOEventEmitter()
        self._setup_event_handlers()

    # ----------------------------------------------------------------------
    # Event Handler Setup
    # ----------------------------------------------------------------------

    def _setup_event_handlers(self):
        self.emitter.on(self.es_event_handler, self.push_event)
        # self.emitter.on(self.es_event_handler, lambda data: asyncio.create_task(self.push_event(data)))  ##### new line


    # ----------------------------------------------------------------------
    # Service Registration
    # ----------------------------------------------------------------------

    async def is_service_registered(self):
        logger.info(f"Checking if external service is registered for ID: {self.service_id}")
        return await api_is_external_service_registered(
            self.scheme, self.host, self.port, self.username, self.password, self.service_id
        )

    async def register_service(self):
        logger.info("Registering external service...")
        self.service_id = await api_register_external_service(
            self.scheme, self.host, self.port, self.username, self.password, self.registration_data
        )
        return self.service_id

    # ----------------------------------------------------------------------
    # Target Events
    # ----------------------------------------------------------------------

    def push_new_target_event_object(self, event_object: TargetEventObject):
        self.events.append(event_object)
        logger.debug(f"Added new target event object: {event_object}")

    def remove_target_event_object(self, event_object: TargetEventObject):
        self.events.remove(event_object)
        logger.debug(f"Removed target event object: {event_object}")

    async def connect_service(self):
        logger.info("Connecting to external service...")
        connection_status = await api_connect_external_service(
            self.scheme, self.host, self.port, self.username, self.password, self.service_id
        )

        logger.info(f"Connection status: {connection_status}")

        self.push_token = connection_status.get('pushToken')
        self.notification_token = connection_status.get('notificationToken')
        self.targets = connection_status.get('targets', [])
        self.events = connection_status.get('events', [])

        logger.info(f"Push token: {self.push_token}")
        logger.info(f"Notification token: {self.notification_token}")

        return connection_status

    async def add_target_channel_to_server(self, target_id):
        logger.info("Adding target to external service...")
        return await api_add_target_channel_to_external_service(
            self.scheme, self.host, self.port, self.username, self.password, self.service_id, target_id
        )

    async def add_target_channels_to_server(self):
        logger.info("Adding target channels to server...")
        if not self.channels:
            logger.info("No channels defined. Skipping adding target channels.")
            return
        for channel in self.channels:
            target_id = channel.get('id')
            await self.add_target_channel_to_server(target_id)
            logger.debug(f"Added target channel {target_id} to external service.")

    async def add_target_event_to_server(self, event_object: TargetEventObject):
        logger.debug("Adding target event to external service...")
        return await api_add_target_event_to_external_service(
            self.scheme, self.host, self.port, self.username, self.password, self.service_id, event_object
        )

    async def add_target_events_to_server(self):
        logger.debug("Adding target events to server...")
        if not self.events:
            logger.debug("No events defined. Skipping adding target events.")
            return

        for event in self.events:
            await self.add_target_event_to_server(event)
            logger.debug(f"Added target event {event} to external service.")

    # ----------------------------------------------------------------------
    # Push Connection
    # ----------------------------------------------------------------------

    async def initialize_push_external_service_events_connection(self):
        logger.info("Initializing push connection...")
        reader, writer = await api_push_external_service_events(
            self.scheme, self.host, self.port, self.service_id, self.push_token, self.boundary
        )
        self.event_writer = writer

        await self.send_chunk(f"--{self.boundary}\r\n".encode("utf-8"))
        logger.debug("Sent initial boundary.")
        logger.info("Push connection initialized.")

    # ----------------------------------------------------------------------
    # Search Requests Connection
    # ----------------------------------------------------------------------

    async def initialize_search_requests_connection(self):
        logger.info("Initializing search requests connection...")
        logger.info("Service ID: %s", self.service_id)
        logger.info("Notification Token: %s", self.notification_token)
        logger.info("Host: %s", self.host)
        logger.info("Port: %s", self.port)

        conn = await api_retrieve_external_service_search_requests(
            scheme=self.scheme,
            host=self.host,
            port=self.port,
            service_id=self.service_id,
            notification_token=self.notification_token,
            username=self.username,
            password=self.password
        )

        if not conn:
            logger.error("Failed to establish search requests connection")
            return

        reader, writer = conn

        try:
            while True:
                line = await reader.readline()
                if line == b"\r\n" or not line:
                    break

            buffer = b""
            boundary = b"--searchRequestBoundary"

            while True:
                chunk = await reader.read(8192)
                if not chunk:
                    break

                buffer += chunk
                print(buffer)

                while boundary in buffer:
                    parts = buffer.split(boundary, 1)
                    if len(parts) < 2:
                        break

                    message, buffer = parts
                    message = message.strip()

                    if not message or message.startswith(b"\r\n"):
                        continue

                    json_start = message.find(b"{")
                    if json_start != -1:
                        try:
                            json_str = message[json_start:].decode("utf-8")
                            request = json.loads(json_str)

                            logger.info("Received Search Request:")
                            logger.info(json.dumps(request, indent=2))

                        except Exception as e:
                            logger.error(f"Failed to parse search request: {e}")

        except asyncio.CancelledError:
            logger.info("Search requests connection cancelled")
        except Exception as e:
            logger.error(f"Error in search requests connection: {e}")
        finally:
            writer.close()
            await writer.wait_closed()
            logger.info("Search requests connection closed")

    # ----------------------------------------------------------------------
    # Event Push
    # ----------------------------------------------------------------------

    def trigger_external_service_event(self, external_service_event: EsEvent):
        event_data = external_service_event.to_dict()
        self.emitter.emit(self.es_event_handler, event_data)

    async def handle_service_registration(self):
        is_registered = await self.is_service_registered()
        if not is_registered:
            logger.debug("Service not registered. Registering now...")
            self.service_id = await self.register_service()
            self.controller.update_server(self.uid, {"service_id": self.service_id})
            logger.debug(f"Server config updated with new service ID: {self.service_id}")
        else:
            logger.debug(f"Service already registered with ID: {self.service_id}")

    async def connect(self):
        await self.handle_service_registration()
        await self.add_target_channels_to_server()
        await self.add_target_events_to_server()
        await self.connect_service()
        await self.initialize_push_external_service_events_connection()

        self.search_requests_task = asyncio.create_task(
            self.initialize_search_requests_connection()
        )
        logger.info("Search requests connection initialized in background")

    # ----------------------------------------------------------------------
    # Push Event
    # ----------------------------------------------------------------------

    async def send_chunk(self, data):
        try:
            self.event_writer.write(data)
            self.event_writer.write(b"\r\n") ### added new line 
            await self.event_writer.drain()

        except Exception as e:
            logger.error(f"Error sending chunk: {e}")
            raise e

    async def push_event(self, event_data):
        logger.debug(f"Pushing event data: {event_data}")

        part = (f"{json.dumps(event_data)}\r\n--{self.boundary}\r\n").encode("utf-8")

        await self.send_chunk(part)
        print("PUSH_EVENT CALLED")

        logger.debug("Event sent successfully.")
