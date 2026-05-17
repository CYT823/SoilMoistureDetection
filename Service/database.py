from contextlib import contextmanager

import mysql.connector
from fastapi import HTTPException
from mysql.connector import Error

from config import settings


def get_db_config():
    return {
        "host": settings.mysql_host,
        "port": settings.mysql_port,
        "user": settings.mysql_user,
        "password": settings.mysql_password,
        "database": settings.mysql_database,
    }


@contextmanager
def db_cursor(dictionary=False):
    # Short-lived connections avoid stale connection problems during local testing.
    connection = None
    cursor = None

    try:
        connection = mysql.connector.connect(**get_db_config())
        cursor = connection.cursor(dictionary=dictionary)
        yield connection, cursor
    except Error as exc:
        if connection:
            connection.rollback()
        raise HTTPException(status_code=500, detail=f"Database error: {exc}") from exc
    finally:
        if cursor:
            cursor.close()
        if connection:
            connection.close()

