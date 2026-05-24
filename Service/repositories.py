from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from database import db_cursor
from config import settings

TAIPEI_TZ = ZoneInfo("Asia/Taipei")
_UNSET = object()


def taipei_now():
    # Store a Taipei wall-clock DATETIME so deploy server timezone does not matter.
    return datetime.now(TAIPEI_TZ).replace(tzinfo=None)


def normalize_taipei_datetime(value: datetime | None):
    if value is None:
        return taipei_now()

    if value.tzinfo is None:
        return value

    return value.astimezone(TAIPEI_TZ).replace(tzinfo=None)


def insert_sensor_data(
    moisture: int,
    is_watering: bool | None,
    is_fan_on: bool | None = None,
    created_at: datetime | None = None,
):
    # Store every ESP32 reading first; event tracking is derived afterward.
    recorded_at = normalize_taipei_datetime(created_at)

    with db_cursor() as (connection, cursor):
        cursor.execute(
            """
            INSERT INTO moisture_data (moisture, is_watering, is_fan_on, created_at)
            VALUES (%s, %s, %s, %s)
            """,
            (moisture, is_watering, is_fan_on, recorded_at),
        )
        connection.commit()
        return recorded_at


def get_previous_watering_state():
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT is_watering
            FROM moisture_data
            WHERE is_watering IS NOT NULL
            ORDER BY created_at DESC
            LIMIT 1
            """
        )
        row = cursor.fetchone()
        return None if row is None else bool(row["is_watering"])


def update_watering_event(
    is_watering: bool | None,
    previous_state: bool | None | object = _UNSET,
    event_time: datetime | None = None,
):
    # Create or close watering events when the pump state changes.
    if is_watering is None:
        return

    if previous_state is _UNSET:
        previous_state = get_previous_watering_state()

    recorded_at = normalize_taipei_datetime(event_time)

    with db_cursor() as (connection, cursor):
        if is_watering and previous_state is not True:
            cursor.execute(
                """
                INSERT INTO watering_events (started_at)
                VALUES (%s)
                """,
                (recorded_at,),
            )
        elif not is_watering and previous_state is True:
            cursor.execute(
                """
                UPDATE watering_events
                SET ended_at = %s,
                    duration_seconds = TIMESTAMPDIFF(SECOND, started_at, %s)
                WHERE ended_at IS NULL
                ORDER BY started_at DESC
                LIMIT 1
                """,
                (recorded_at, recorded_at),
            )
        connection.commit()


def get_latest_record():
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT id, moisture, is_watering, is_fan_on, created_at
            FROM moisture_data
            ORDER BY created_at DESC
            LIMIT 1
            """
        )
        return cursor.fetchone()


def get_device_control():
    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            """
            INSERT INTO device_control (id, pump_mode, fan_mode)
            VALUES (1, 'auto', 'auto')
            ON DUPLICATE KEY UPDATE id = id
            """
        )
        connection.commit()

        cursor.execute(
            """
            SELECT pump_mode AS pump, fan_mode AS fan, updated_at
            FROM device_control
            WHERE id = 1
            """
        )
        return cursor.fetchone()


def update_device_control(pump: str, fan: str):
    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            """
            INSERT INTO device_control (id, pump_mode, fan_mode)
            VALUES (1, %s, %s)
            ON DUPLICATE KEY UPDATE
                pump_mode = VALUES(pump_mode),
                fan_mode = VALUES(fan_mode),
                updated_at = UTC_TIMESTAMP() + INTERVAL 8 HOUR
            """,
            (pump, fan),
        )
        connection.commit()

        cursor.execute(
            """
            SELECT pump_mode AS pump, fan_mode AS fan, updated_at
            FROM device_control
            WHERE id = 1
            """
        )
        return cursor.fetchone()


def ensure_camera_control():
    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            """
            INSERT INTO camera_control (id, capture_interval_seconds)
            VALUES (1, %s)
            ON DUPLICATE KEY UPDATE
                capture_interval_seconds = VALUES(capture_interval_seconds)
            """,
            (settings.camera_capture_interval_seconds,),
        )
        connection.commit()

        cursor.execute(
            """
            SELECT
                capture_requested,
                request_id,
                capture_interval_seconds,
                flash_enabled,
                requested_flash_enabled,
                updated_at,
                last_captured_at
            FROM camera_control
            WHERE id = 1
            """
        )
        row = cursor.fetchone()
        if row:
            row["capture_requested"] = bool(row["capture_requested"])
            row["flash_enabled"] = bool(row["flash_enabled"])
            row["requested_flash_enabled"] = bool(row["requested_flash_enabled"])
        return row


def update_camera_control(flash_enabled: bool):
    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            """
            INSERT INTO camera_control (id, capture_interval_seconds, flash_enabled)
            VALUES (1, %s, %s)
            ON DUPLICATE KEY UPDATE
                capture_interval_seconds = VALUES(capture_interval_seconds),
                flash_enabled = VALUES(flash_enabled),
                updated_at = UTC_TIMESTAMP() + INTERVAL 8 HOUR
            """,
            (settings.camera_capture_interval_seconds, flash_enabled),
        )
        connection.commit()
        return ensure_camera_control()


def request_camera_capture(flash_enabled: bool = False):
    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            """
            INSERT INTO camera_control (
                id,
                capture_requested,
                request_id,
                capture_interval_seconds,
                requested_flash_enabled,
                updated_at
            )
            VALUES (1, TRUE, 1, %s, %s, UTC_TIMESTAMP() + INTERVAL 8 HOUR)
            ON DUPLICATE KEY UPDATE
                capture_requested = TRUE,
                request_id = request_id + 1,
                capture_interval_seconds = VALUES(capture_interval_seconds),
                requested_flash_enabled = VALUES(requested_flash_enabled),
                updated_at = UTC_TIMESTAMP() + INTERVAL 8 HOUR
            """,
            (settings.camera_capture_interval_seconds, flash_enabled),
        )
        connection.commit()
        return ensure_camera_control()


def insert_camera_image(
    image_data: bytes,
    content_type: str,
    capture_type: str,
    request_id: int | None = None,
    flash_enabled: bool = False,
    captured_at: datetime | None = None,
):
    recorded_at = normalize_taipei_datetime(captured_at)

    with db_cursor(dictionary=True) as (connection, cursor):
        cursor.execute(
            """
            INSERT INTO camera_images (
                image_data,
                content_type,
                image_size,
                capture_type,
                request_id,
                flash_enabled,
                captured_at
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (
                image_data,
                content_type,
                len(image_data),
                capture_type,
                request_id,
                flash_enabled,
                recorded_at,
            ),
        )
        image_id = cursor.lastrowid

        cursor.execute(
            """
            UPDATE camera_control
            SET capture_requested = CASE
                    WHEN %s IS NOT NULL AND request_id <= %s THEN FALSE
                    ELSE capture_requested
                END,
                requested_flash_enabled = CASE
                    WHEN %s IS NOT NULL AND request_id <= %s THEN FALSE
                    ELSE requested_flash_enabled
                END,
                last_captured_at = %s,
                updated_at = UTC_TIMESTAMP() + INTERVAL 8 HOUR
            WHERE id = 1
            """,
            (request_id, request_id, request_id, request_id, recorded_at),
        )

        connection.commit()
        return image_id


def get_camera_image_records(limit: int = 12):
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT
                id,
                capture_type,
                request_id,
                flash_enabled,
                content_type,
                image_size,
                captured_at
            FROM camera_images
            ORDER BY captured_at DESC
            LIMIT %s
            """,
            (limit,),
        )
        rows = cursor.fetchall()
        for row in rows:
            row["flash_enabled"] = bool(row["flash_enabled"])
        return rows


def get_latest_camera_image_record():
    records = get_camera_image_records(limit=1)
    return records[0] if records else None


def get_camera_image_blob(image_id: int):
    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT image_data, content_type, captured_at
            FROM camera_images
            WHERE id = %s
            """,
            (image_id,),
        )
        return cursor.fetchone()


def delete_camera_image(image_id: int):
    with db_cursor() as (connection, cursor):
        cursor.execute(
            """
            DELETE FROM camera_images
            WHERE id = %s
            """,
            (image_id,),
        )
        deleted = cursor.rowcount
        connection.commit()
        return deleted > 0


def get_records_since(hours: int, max_points: int | None = None):
    start_time = taipei_now() - timedelta(hours=hours)
    bucket_seconds = max(1, (hours * 3600) // max_points) if max_points else 1

    with db_cursor(dictionary=True) as (_, cursor):
        if bucket_seconds == 1:
            cursor.execute(
                """
                SELECT id, moisture, is_watering, is_fan_on, created_at
                FROM moisture_data
                WHERE created_at >= %s
                ORDER BY created_at ASC
                """,
                (start_time,),
            )
        else:
            cursor.execute(
                """
                SELECT
                    MIN(id) AS id,
                    CAST(ROUND(AVG(moisture)) AS SIGNED) AS moisture,
                    MAX(COALESCE(is_watering, 0)) AS is_watering,
                    MAX(COALESCE(is_fan_on, 0)) AS is_fan_on,
                    MIN(created_at) AS created_at
                FROM moisture_data
                WHERE created_at >= %s
                GROUP BY TIMESTAMPDIFF(SECOND, %s, created_at) DIV %s
                ORDER BY created_at ASC
                """,
                (start_time, start_time, bucket_seconds),
            )
        return cursor.fetchall()


def get_dashboard_data(range_hours: int, max_points: int, daily_days: int):
    now = taipei_now()
    range_start = now - timedelta(hours=range_hours)
    five_day_start = now - timedelta(hours=120)
    daily_start = now - timedelta(days=daily_days)
    bucket_seconds = max(1, (range_hours * 3600) // max_points)

    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT id, moisture, is_watering, is_fan_on, created_at
            FROM moisture_data
            ORDER BY created_at DESC
            LIMIT 1
            """
        )
        latest = cursor.fetchone()

        if bucket_seconds == 1:
            cursor.execute(
                """
                SELECT id, moisture, is_watering, is_fan_on, created_at
                FROM moisture_data
                WHERE created_at >= %s
                ORDER BY created_at ASC
                """,
                (range_start,),
            )
        else:
            cursor.execute(
                """
                SELECT
                    MIN(id) AS id,
                    CAST(ROUND(AVG(moisture)) AS SIGNED) AS moisture,
                    MAX(COALESCE(is_watering, 0)) AS is_watering,
                    MAX(COALESCE(is_fan_on, 0)) AS is_fan_on,
                    MIN(created_at) AS created_at
                FROM moisture_data
                WHERE created_at >= %s
                GROUP BY TIMESTAMPDIFF(SECOND, %s, created_at) DIV %s
                ORDER BY created_at ASC
                """,
                (range_start, range_start, bucket_seconds),
            )
        range_records = cursor.fetchall()

        range_stats = _get_summary_stats(cursor, range_hours, range_start)
        five_day_stats = _get_summary_stats(cursor, 120, five_day_start)
        daily_stats = _get_daily_stats(cursor, daily_start)

        cursor.execute(
            """
            SELECT id, started_at, ended_at, duration_seconds
            FROM watering_events
            WHERE started_at >= %s
            ORDER BY started_at ASC
            """,
            (daily_start,),
        )
        watering_events = cursor.fetchall()

        return {
            "latest": latest,
            "range_records": range_records,
            "range_stats": range_stats,
            "five_day_stats": five_day_stats,
            "daily_stats": daily_stats,
            "watering_events": watering_events,
        }


def get_watering_events_since(days: int):
    start_time = taipei_now() - timedelta(days=days)

    with db_cursor(dictionary=True) as (_, cursor):
        cursor.execute(
            """
            SELECT id, started_at, ended_at, duration_seconds
            FROM watering_events
            WHERE started_at >= %s
            ORDER BY started_at ASC
            """,
            (start_time,),
        )
        return cursor.fetchall()


def _get_summary_stats(cursor, hours: int, start_time: datetime):
    cursor.execute(
        """
        SELECT
            COUNT(*) AS reading_count,
            ROUND(AVG(moisture), 2) AS average_moisture,
            MIN(moisture) AS minimum_moisture,
            MAX(moisture) AS maximum_moisture
        FROM moisture_data
        WHERE created_at >= %s
        """,
        (start_time,),
    )
    moisture_stats = cursor.fetchone()

    cursor.execute(
        """
        SELECT moisture AS latest_moisture
        FROM moisture_data
        ORDER BY created_at DESC
        LIMIT 1
        """
    )
    latest = cursor.fetchone()

    cursor.execute(
        """
        SELECT
            COUNT(*) AS watering_call_count,
            COALESCE(SUM(duration_seconds), 0) AS watering_total_seconds
        FROM watering_events
        WHERE started_at >= %s
        """,
        (start_time,),
    )
    watering_stats = cursor.fetchone()

    return {
        "range_hours": hours,
        "reading_count": moisture_stats["reading_count"],
        "average_moisture": moisture_stats["average_moisture"],
        "minimum_moisture": moisture_stats["minimum_moisture"],
        "maximum_moisture": moisture_stats["maximum_moisture"],
        "latest_moisture": latest["latest_moisture"] if latest else None,
        "watering_call_count": watering_stats["watering_call_count"],
        "watering_total_seconds": int(watering_stats["watering_total_seconds"]),
    }


def get_summary_stats(hours: int):
    start_time = taipei_now() - timedelta(hours=hours)

    with db_cursor(dictionary=True) as (_, cursor):
        return _get_summary_stats(cursor, hours, start_time)


def _get_daily_stats(cursor, start_time: datetime):
    cursor.execute(
        """
        SELECT
            DATE(created_at) AS record_date,
            COUNT(*) AS reading_count,
            ROUND(AVG(moisture), 2) AS average_moisture,
            MIN(moisture) AS minimum_moisture,
            MAX(moisture) AS maximum_moisture
        FROM moisture_data
        WHERE created_at >= %s
        GROUP BY DATE(created_at)
        ORDER BY record_date ASC
        """,
        (start_time,),
    )
    moisture_rows = cursor.fetchall()

    cursor.execute(
        """
        SELECT
            DATE(started_at) AS record_date,
            COUNT(*) AS watering_call_count,
            COALESCE(SUM(duration_seconds), 0) AS watering_total_seconds
        FROM watering_events
        WHERE started_at >= %s
        GROUP BY DATE(started_at)
        """,
        (start_time,),
    )
    watering_rows = {
        row["record_date"]: row
        for row in cursor.fetchall()
    }

    results = []
    for row in moisture_rows:
        watering = watering_rows.get(row["record_date"], {})
        results.append(
            {
                **row,
                "watering_call_count": watering.get("watering_call_count", 0),
                "watering_total_seconds": int(watering.get("watering_total_seconds", 0)),
            }
        )

    return results


def get_daily_stats(days: int):
    start_time = taipei_now() - timedelta(days=days)

    with db_cursor(dictionary=True) as (_, cursor):
        return _get_daily_stats(cursor, start_time)
