import aiosqlite
import os
import logging
from typing import List, Tuple, Any, Optional

from singleton import SingletonMeta

from utils.es_dataclasses import EsEventDB

# Configure logging
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)  # Set to DEBUG for detailed logs

# Create console handler with a higher log level
ch = logging.StreamHandler()
ch.setLevel(logging.DEBUG)

# Create formatter and add it to the handlers
formatter = logging.Formatter(
    '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
ch.setFormatter(formatter)

# Add the handlers to the logger
if not logger.hasHandlers():
    logger.addHandler(ch)


class DatabaseController(metaclass=SingletonMeta):
    def __init__(self, db_file: str):
        """
        Initializes the DatabaseController.

        Args:
            db_file (str): Path to the SQLite database file.
        """
        self.db_file = db_file
        print("\n\n-----------------------------------")
        print(f"Database file: {self.db_file}")
        self.conn: Optional[aiosqlite.Connection] = None
        self.cursor: Optional[aiosqlite.Cursor] = None

    async def __aenter__(self):
        """
        Enters the asynchronous context manager.

        Checks if the database file exists. If not, creates the database and initializes tables.

        Returns:
            DatabaseController: The instance itself.
        """
        db_exists = os.path.exists(self.db_file)
        try:
            self.conn = await aiosqlite.connect(self.db_file)
            self.cursor = await self.conn.cursor()
            # logger.debug(f"Connected to async database at '{self.db_file}'.")

            if not db_exists:
                logger.debug(f"Database file '{self.db_file}' does not exist. Creating new database and tables.")
                await self.create_table()
            else:
                # logger.debug(f"Database file '{self.db_file}' found.")
                pass
        except Exception as e:
            logger.error(f"Error connecting to the database: {e}")
            raise

        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """
        Exits the asynchronous context manager.

        Ensures that the database connection is properly closed.

        Args:
            exc_type: Exception type.
            exc_val: Exception value.
            exc_tb: Exception traceback.
        """
        await self.close()
        if exc_type:
            logger.error(f"An exception occurred: {exc_val}")

    async def create_table(self):
        """
        Creates the 'events' table in the database if it does not exist.
        """
        try:
            await self.cursor.execute(
                '''
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    time REAL,
                    time2 INTEGER,
                    serverUid TEXT,
                    serviceId INTEGER,
                    channelId INTEGER,
                    text TEXT
                )
                '''
            )
            await self.conn.commit()
            logger.info(
                "Table 'events' created successfully or already exists.")
        except Exception as e:
            logger.error(f"Error creating table: {e}")
            raise

    async def insert_event(self,
                           event_db: EsEventDB):
        #    time: float, time2: int, server_uid: str,
        #    service_id: int, channel_id: int, text: str):
        """
        Inserts a new recognition record into the 'events' table.

        Args:
            time (float): Timestamp or time-related value.
            time2 (int): Secondary time-related value.
            server_uid (str): Unique identifier for the server.
            service_id (int): Identifier for the service.
            channel_id (int): Identifier for the channel.
            text (str): Recognition text.
        """
        try:
            await self.cursor.execute(
                '''
                INSERT INTO events (time, time2, serverUid, serviceId, channelId, text)
                VALUES (?, ?, ?, ?, ?, ?)
                ''',
                (event_db.time, event_db.time2, event_db.server_uid,
                 event_db.service_id, event_db.channel_id, event_db.text)
            )
            await self.conn.commit()
            # logger.debug(f"Inserted recognition record: time={event_db.time}, time2={event_db.time2}, serverUid='{event_db.server_uid}', "
            #              f"serviceId={event_db.service_id}, channelId={event_db.channel_id}, text='{event_db.text}'")
        except Exception as e:
            logger.error(f"Error inserting recognition: {e}")
            await self.conn.rollback()
            raise

    async def get_events(self) -> List[Tuple[Any, ...]]:
        """
        Retrieves all recognition records from the 'events' table.

        Returns:
            List[Tuple[Any, ...]]: A list of tuples representing each recognition record.
        """
        try:
            await self.cursor.execute("SELECT * FROM events")
            records = await self.cursor.fetchall()
            # logger.debug(f"Fetched {len(records)} recognition records.")
            return records
        except Exception as e:
            logger.error(f"Error fetching events: {e}")
            raise

    async def close(self):
        """
        Closes the database connection.
        """
        if self.cursor:
            await self.cursor.close()
            # logger.debug("Database cursor closed.")
        if self.conn:
            await self.conn.close()
            # logger.debug("Database connection closed.")
