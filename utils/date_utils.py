import datetime


def to_oadate(dt):
    """
    Converts a timezone-aware datetime object to OADate (OLE Automation Date) format.

    Parameters:
        dt (datetime.datetime): The timezone-aware datetime object to convert.

    Returns:
        float: The OADate representation.
    """
    # Define the OADate base date as timezone-aware in UTC
    oadate_base = datetime.datetime(1899, 12, 30, tzinfo=datetime.timezone.utc)

    # Ensure the input datetime is timezone-aware
    if dt.tzinfo is None:
        raise ValueError("The datetime object must be timezone-aware.")

    # Calculate the difference
    delta = dt - oadate_base
    oadate = delta.days + (delta.seconds + delta.microseconds / 1e6) / 86400
    return oadate


def oadate_now():
    """
    Returns the current time in OADate format.

    Returns:
        float: The current time in OADate format.
    """
    return to_oadate(datetime.datetime.now(datetime.timezone.utc))


def unix_time_now_utc_ms():
    """
    Returns the current time in UTC as Unix time (milliseconds).

    Returns:
        int: The current time in Unix time (milliseconds).
    """
    return int(datetime.datetime.now(datetime.timezone.utc).timestamp() * 1000)
