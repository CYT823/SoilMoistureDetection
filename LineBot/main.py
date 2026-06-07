import base64
import hashlib
import io
import hmac
import json
import logging
import time
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from fastapi import FastAPI, Header, HTTPException, Request as FastAPIRequest
from fastapi.responses import FileResponse

try:
    from .config import settings
except ImportError:
    from config import settings

DRY_SENSOR_VALUE = 2100
WET_SENSOR_VALUE = 1600
LINE_REPLY_API_URL = "https://api.line.me/v2/bot/message/reply"
DASHBOARD_URL = "https://soil.zeabur.app"
TREND_IMAGE_DIR = Path(__file__).resolve().parent / "generated_charts"
TREND_IMAGE_TTL_SECONDS = 60 * 60

app = FastAPI(title="Soil Moisture LineBot")
logger = logging.getLogger("soil_linebot")


def raw_to_moisture_percent(raw_value):
    if raw_value is None:
        return None

    raw_range = DRY_SENSOR_VALUE - WET_SENSOR_VALUE
    percentage = ((DRY_SENSOR_VALUE - raw_value) / raw_range) * 100
    return max(0, min(100, round(percentage)))


def normalize_boolean(value):
    if value in (True, 1, "1"):
        return True
    if value in (False, 0, "0"):
        return False
    return None


def is_chinese_text(text: str):
    return any("\u4e00" <= character <= "\u9fff" for character in text)


def format_datetime(value):
    if not value:
        return "--"

    normalized = value.replace(" ", "T") if isinstance(value, str) else value
    try:
        return datetime.fromisoformat(normalized).strftime("%Y-%m-%d %H:%M:%S")
    except (TypeError, ValueError):
        return str(value)


def format_duration(seconds, language: str):
    if seconds is None:
        return "執行中" if language == "zh" else "Running"
    if seconds < 60:
        return f"{seconds} 秒" if language == "zh" else f"{seconds}s"

    minutes, remaining_seconds = divmod(seconds, 60)
    if language == "zh":
        return (
            f"{minutes} 分鐘"
            if remaining_seconds == 0
            else f"{minutes} 分鐘 {remaining_seconds} 秒"
        )

    return f"{minutes}m" if remaining_seconds == 0 else f"{minutes}m {remaining_seconds}s"


def format_state(value, language: str):
    state = normalize_boolean(value)
    if language == "zh":
        return "開啟" if state is True else "關閉" if state is False else "未知"
    return "ON" if state is True else "OFF" if state is False else "Unknown"


def format_mode(mode: str | None, language: str):
    if language == "zh":
        return {"auto": "自動", "on": "強制開啟", "off": "強制關閉"}.get(mode, "未知")
    return {"auto": "Auto", "on": "Force ON", "off": "Force OFF"}.get(mode, "Unknown")


def verify_line_signature(body: bytes, signature: str | None):
    if not settings.line_channel_secret:
        raise HTTPException(status_code=500, detail="LINE_CHANNEL_SECRET is not set")
    if not signature:
        raise HTTPException(status_code=400, detail="Missing LINE signature")

    digest = hmac.new(
        settings.line_channel_secret.encode("utf-8"),
        body,
        hashlib.sha256,
    ).digest()
    expected_signature = base64.b64encode(digest).decode("utf-8")

    if not hmac.compare_digest(expected_signature, signature):
        raise HTTPException(status_code=400, detail="Invalid LINE signature")


def call_soil_api(
    path: str,
    method: str = "GET",
    payload: dict | None = None,
    params: dict | None = None,
    admin: bool = False,
):
    query = f"?{urlencode(params)}" if params else ""
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    if admin:
        headers["X-Admin-Token"] = settings.soil_api_admin_token

    request = Request(
        f"{settings.soil_api_base_url}{path}{query}",
        data=data,
        headers=headers,
        method=method,
    )

    try:
        with urlopen(request, timeout=10) as response:
            return json.loads(response.read().decode("utf-8"))
    except (HTTPError, URLError, TimeoutError) as exc:
        raise RuntimeError(f"Could not call Soil API: {exc}") from exc


def reply_to_line(reply_token: str, messages):
    if not settings.line_channel_access_token:
        raise HTTPException(status_code=500, detail="LINE_CHANNEL_ACCESS_TOKEN is not set")

    if isinstance(messages, str):
        line_messages = [{"type": "text", "text": messages[:5000]}]
    else:
        line_messages = messages[:5]

    payload = json.dumps(
        {
            "replyToken": reply_token,
            "messages": line_messages,
        }
    ).encode("utf-8")

    request = Request(
        LINE_REPLY_API_URL,
        data=payload,
        headers={
            "Authorization": f"Bearer {settings.line_channel_access_token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )

    try:
        with urlopen(request, timeout=10):
            return
    except (HTTPError, URLError, TimeoutError) as exc:
        raise RuntimeError(f"Could not reply to LINE: {exc}") from exc


def build_current_status_reply(language: str):
    record = call_soil_api("/data/latest")
    control = call_soil_api("/control")

    if not record:
        return "目前沒有濕度資料。" if language == "zh" else "No moisture data found yet."

    moisture_percent = raw_to_moisture_percent(record.get("moisture"))
    moisture_text = f"{moisture_percent}%" if moisture_percent is not None else "Unknown"

    if language == "zh":
        return "\n".join(
            [
                "目前狀態",
                f"濕度: {moisture_text}",
                f"原始值: {record.get('moisture')}",
                f"水泵狀態: {format_state(record.get('is_watering'), language)}",
                f"風扇狀態: {format_state(record.get('is_fan_on'), language)}",
                f"水泵控制: {format_mode(control.get('pump'), language)}",
                f"風扇控制: {format_mode(control.get('fan'), language)}",
                f"更新時間: {format_datetime(record.get('created_at'))}",
            ]
        )

    return "\n".join(
        [
            "Current status",
            f"Moisture: {moisture_text}",
            f"Raw sensor: {record.get('moisture')}",
            f"Pump state: {format_state(record.get('is_watering'), language)}",
            f"Fan state: {format_state(record.get('is_fan_on'), language)}",
            f"Pump command: {format_mode(control.get('pump'), language)}",
            f"Fan command: {format_mode(control.get('fan'), language)}",
            f"Updated: {format_datetime(record.get('created_at'))}",
        ]
    )


def build_control_reply(language: str):
    control = call_soil_api("/control")

    if language == "zh":
        return "\n".join(
            [
                "目前遠端控制",
                f"水泵: {format_mode(control.get('pump'), language)}",
                f"風扇: {format_mode(control.get('fan'), language)}",
                f"更新時間: {format_datetime(control.get('updated_at'))}",
            ]
        )

    return "\n".join(
        [
            "Current remote control",
            f"Pump: {format_mode(control.get('pump'), language)}",
            f"Fan: {format_mode(control.get('fan'), language)}",
            f"Updated: {format_datetime(control.get('updated_at'))}",
        ]
    )


def build_latest_watering_reply(language: str):
    events = call_soil_api("/watering/events", params={"days": 30})

    if not events:
        return (
            "過去 30 天沒有澆水紀錄。"
            if language == "zh"
            else "No watering record found in the past 30 days."
        )

    event = events[-1]

    if language == "zh":
        return "\n".join(
            [
                "最近一次澆水",
                f"開始: {format_datetime(event.get('started_at'))}",
                f"結束: {format_datetime(event.get('ended_at')) if event.get('ended_at') else '執行中'}",
                f"時間: {format_duration(event.get('duration_seconds'), language)}",
            ]
        )

    return "\n".join(
        [
            "Latest watering record",
            f"Start: {format_datetime(event.get('started_at'))}",
            f"End: {format_datetime(event.get('ended_at')) if event.get('ended_at') else 'Running'}",
            f"Duration: {format_duration(event.get('duration_seconds'), language)}",
        ]
    )


def update_remote_control(device: str, mode: str, language: str):
    control = call_soil_api("/control", method="PATCH", payload={device: mode}, admin=True)
    device_name = {
        ("pump", "zh"): "水泵",
        ("fan", "zh"): "風扇",
        ("pump", "en"): "Pump",
        ("fan", "en"): "Fan",
    }[(device, language)]

    if language == "zh":
        return "\n".join(
            [
                f"{device_name}已更新為: {format_mode(mode, language)}",
                f"水泵: {format_mode(control.get('pump'), language)}",
                f"風扇: {format_mode(control.get('fan'), language)}",
            ]
        )

    return "\n".join(
        [
            f"{device_name} command updated to: {format_mode(mode, language)}",
            f"Pump: {format_mode(control.get('pump'), language)}",
            f"Fan: {format_mode(control.get('fan'), language)}",
        ]
    )


def build_summary_reply(language: str):
    stats = call_soil_api("/stats/summary", params={"hours": 24})
    average = raw_to_moisture_percent(stats.get("average_moisture"))
    lowest = raw_to_moisture_percent(stats.get("maximum_moisture"))
    latest = raw_to_moisture_percent(stats.get("latest_moisture"))

    if language == "zh":
        return "\n".join(
            [
                "24 小時摘要",
                f"資料筆數: {stats.get('reading_count')}",
                f"目前濕度: {latest}%",
                f"平均濕度: {average}%",
                f"最低濕度: {lowest}%",
                f"澆水次數: {stats.get('watering_call_count')}",
                f"澆水總時間: {format_duration(stats.get('watering_total_seconds'), language)}",
            ]
        )

    return "\n".join(
        [
            "24-hour summary",
            f"Readings: {stats.get('reading_count')}",
            f"Latest moisture: {latest}%",
            f"Average moisture: {average}%",
            f"Lowest moisture: {lowest}%",
            f"Watering calls: {stats.get('watering_call_count')}",
            f"Total watering time: {format_duration(stats.get('watering_total_seconds'), language)}",
        ]
    )


def build_trend_reply(language: str):
    records = call_soil_api("/data/range", params={"hours": 5, "max_points": 100})

    if not records:
        return "沒有可用的趨勢資料。" if language == "zh" else "No trend data available."

    points = [raw_to_moisture_percent(record.get("moisture")) for record in records]
    points = [point for point in points if point is not None]
    if not points:
        return "沒有可用的趨勢資料。" if language == "zh" else "No trend data available."

    ticks = "▁▂▃▄▅▆▇█"
    chart = "".join(ticks[min(7, max(0, round(point / 100 * 7)))] for point in points[-32:])
    first_time = format_datetime(records[0].get("created_at"))
    last_time = format_datetime(records[-1].get("created_at"))

    if language == "zh":
        return "\n".join(
            [
                "近 5 小時濕度趨勢",
                chart,
                f"開始: {first_time}",
                f"結束: {last_time}",
                f"最新: {points[-1]}%",
                f"最高: {max(points)}%",
                f"最低: {min(points)}%",
            ]
        )

    return "\n".join(
        [
            "Moisture trend, last 5 hours",
            chart,
            f"Start: {first_time}",
            f"End: {last_time}",
            f"Latest: {points[-1]}%",
            f"Highest: {max(points)}%",
            f"Lowest: {min(points)}%",
        ]
    )


def create_trend_image(records: list[dict], language: str):
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.dates as mdates
    import matplotlib.pyplot as plt

    timestamps = []
    moisture_values = []
    for record in records:
        moisture = raw_to_moisture_percent(record.get("moisture"))
        created_at = record.get("created_at")
        if moisture is None or not created_at:
            continue

        try:
            timestamp = datetime.fromisoformat(str(created_at).replace(" ", "T").replace("Z", "+00:00"))
        except ValueError:
            continue

        timestamps.append(timestamp)
        moisture_values.append(moisture)

    fig, ax = plt.subplots(figsize=(8, 4.5), dpi=160)
    fig.patch.set_facecolor("#f8fafc")
    ax.set_facecolor("#ffffff")

    title = "Last 5 Hours Moisture Trend" if language != "zh" else "Moisture Trend, Last 5 Hours"
    ax.set_title(title, fontsize=14, pad=14)
    ax.set_ylabel("Moisture (%)")
    ax.set_ylim(0, 100)
    ax.grid(True, color="#e2e8f0", linewidth=0.8)

    if timestamps:
        ax.plot(
            timestamps,
            moisture_values,
            color="#2563eb",
            linewidth=2.5,
            marker="o",
            markersize=4,
        )
        ax.fill_between(timestamps, moisture_values, color="#93c5fd", alpha=0.25)
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        latest = moisture_values[-1]
        ax.annotate(
            f"{latest}%",
            xy=(timestamps[-1], latest),
            xytext=(8, 8),
            textcoords="offset points",
            color="#1d4ed8",
            fontsize=11,
            weight="bold",
        )
    else:
        message = "No trend data available" if language != "zh" else "No trend data available"
        ax.text(
            0.5,
            0.5,
            message,
            ha="center",
            va="center",
            transform=ax.transAxes,
            fontsize=14,
            color="#475569",
        )

    fig.autofmt_xdate(rotation=0)
    fig.tight_layout()

    image = io.BytesIO()
    fig.savefig(image, format="png", bbox_inches="tight")
    plt.close(fig)
    image.seek(0)
    return image.getvalue()


def cleanup_old_trend_images():
    if not TREND_IMAGE_DIR.exists():
        return

    cutoff = time.time() - TREND_IMAGE_TTL_SECONDS
    for image_path in TREND_IMAGE_DIR.glob("*.png"):
        try:
            if image_path.stat().st_mtime < cutoff:
                image_path.unlink()
        except OSError:
            continue


def save_trend_image(language: str):
    records = call_soil_api("/data/range", params={"hours": 5, "max_points": 100})
    image = create_trend_image(records, language)

    TREND_IMAGE_DIR.mkdir(parents=True, exist_ok=True)
    cleanup_old_trend_images()

    image_name = f"{uuid4().hex}.png"
    image_path = TREND_IMAGE_DIR / image_name
    image_path.write_bytes(image)
    return image_name


def build_trend_messages(language: str, base_url: str | None):
    if not base_url or not base_url.startswith("https://"):
        return build_trend_reply(language)

    image_name = save_trend_image(language)
    chart_url = f"{base_url}/trend-images/{image_name}"
    logger.info("Generated LINE trend chart URL: %s", chart_url)
    return [
        {
            "type": "image",
            "originalContentUrl": chart_url,
            "previewImageUrl": chart_url,
        },
    ]


def build_camera_messages(language: str, flash_enabled: bool = False):
    request = call_soil_api(
        "/camera/capture-request",
        method="POST",
        payload={"reason": "linebot", "flashEnabled": flash_enabled},
        admin=True,
    )
    request_id = request.get("request_id")
    if language == "zh":
        flash_text = "，並會使用閃光燈" if flash_enabled else ""
        text = f"已送出拍照要求 #{request_id}{flash_text}。ESP32-CAM 會在下一次輪詢時上傳。"
    else:
        flash_text = " with flash" if flash_enabled else ""
        text = f"Capture request #{request_id}{flash_text} sent. ESP32-CAM will upload on its next poll."

    latest = wait_for_camera_image(request_id)
    if not latest or not settings.soil_api_base_url.startswith("https://"):
        return text

    image_url = signed_camera_image_url(
        latest.get("image_url"),
        latest.get("id"),
        processed=True,
    )
    if not image_url:
        return text

    return [
        {"type": "text", "text": text},
        {
            "type": "image",
            "originalContentUrl": image_url,
            "previewImageUrl": image_url,
        },
    ]


def wait_for_camera_image(request_id: int | None):
    latest = None

    for _ in range(6):
        latest = call_soil_api("/camera/images/latest", admin=True)
        if latest and request_id is not None and latest.get("request_id") == request_id:
            return latest
        time.sleep(2)

    return latest


def signed_camera_image_url(
    image_url: str | None,
    image_id: int | None,
    processed: bool = False,
):
    if not image_url or image_id is None or not settings.soil_api_admin_token:
        return None

    expires = int(time.time()) + 10 * 60
    message = f"{image_id}:{expires}".encode("utf-8")
    signature = hmac.new(
        settings.soil_api_admin_token.encode("utf-8"),
        message,
        hashlib.sha256,
    ).hexdigest()

    parts = urlsplit(image_url)
    public_base = urlsplit(settings.soil_api_base_url)
    if not parts.scheme or not parts.netloc:
        parts = public_base._replace(
            path=image_url if image_url.startswith("/") else f"/{image_url}",
            query="",
            fragment="",
        )
    elif settings.soil_api_base_url.startswith("https://"):
        parts = parts._replace(scheme=public_base.scheme, netloc=public_base.netloc)

    if processed:
        parts = parts._replace(path=f"{parts.path.rstrip('/')}/processed")

    query = dict(parse_qsl(parts.query))
    query.update({"expires": str(expires), "signature": signature})
    return urlunsplit(
        (
            parts.scheme,
            parts.netloc,
            parts.path,
            urlencode(query),
            parts.fragment,
        )
    )


def build_help_reply(language: str):
    if language == "zh":
        return "\n".join(
            [
                "可用指令：",
                
                "=== 設備狀態 ===",
                "狀態 - 目前設備狀態",
                "控制模式 - 目前遠端控制模式",
                
                "=== 控制相關 ===",
                "水泵 開啟 / 水泵 關閉 / 水泵 自動 - 控制水泵",
                "風扇 開啟 / 風扇 關閉 / 風扇 自動 - 控制風扇",
                "拍照 - 依當前設定拍照",
                "閃光拍照 - 使用閃光燈拍照",
                "無閃光拍照 - 不使用閃光燈拍照",
                
                "=== 紀錄相關 ===",
                "澆水紀錄 - 最近一次澆水紀錄",
                "趨勢 - 5 小時濕度趨勢",
                "摘要 - 24 小時摘要",
                f"Dashboard: {DASHBOARD_URL}",
            ]
        )

    return "\n".join(
        [
            "Available commands:",

            "=== Status ===",
            "status - current device state",
            "control mode - current remote control mode",

            "=== Control ===",
            "pump on / pump off / pump auto - control pump",
            "fan on / fan off / fan auto - control fan",
            "photo - capture photo with current flash setting",
            "flashlight photo - capture photo with flash",
            "no flashlight photo - capture photo without flash",
            
            "=== Records ===",
            "watering record - latest watering record",
            "trend - moisture trend for the last 5 hours",
            "summary - 24-hour summary",
            f"Dashboard: {DASHBOARD_URL}",
        ]
    )


def contains_keyword(text: str, keywords: set[str]):
    return text in keywords or any(keyword in text for keyword in keywords)


def parse_camera_flash_enabled(text: str):
    normalized = text.strip().lower().replace("：", " ").replace(":", " ")

    flash_off_keywords = {
        "flash off",
        "flashlight off",
        "light off",
        "led off",
        "turn off flash",
        "turn off flashlight",
        "close flash",
        "close flashlight",
        "no flash",
        "without flash",
        "關閉閃光",
        "關閃光",
        "閃光關閉",
        "無閃光",
        "不要閃光",
        "不用閃光",
        "不開閃光",
        "關閉補光",
        "不用補光",
    }
    flash_on_keywords = {
        "flash on",
        "flashlight on",
        "light on",
        "led on",
        "turn on flash",
        "turn on flashlight",
        "open flash",
        "open flashlight",
        "with flash",
        "use flash",
        "閃光拍照",
        "開啟閃光",
        "開閃光",
        "閃光開啟",
        "使用閃光",
        "補光拍照",
        "開啟補光",
        "開補光",
    }

    if contains_keyword(normalized, flash_off_keywords):
        return False
    if contains_keyword(normalized, flash_on_keywords):
        return True

    return contains_keyword(normalized, {"flash", "flashlight", "light", "led", "閃光", "補光"})


def parse_control_command(text: str):
    normalized = text.strip().lower().replace("：", " ").replace(":", " ")
    words = [word for word in normalized.split() if word]

    device_aliases = {
        "pump": "pump",
        "water": "pump",
        "motor": "pump",
        "水泵": "pump",
        "抽水": "pump",
        "馬達": "pump",
        "fan": "fan",
        "風扇": "fan",
    }
    mode_aliases = {
        "on": "on",
        "open": "on",
        "start": "on",
        "開": "on",
        "開啟": "on",
        "off": "off",
        "close": "off",
        "stop": "off",
        "關": "off",
        "關閉": "off",
        "auto": "auto",
        "automatic": "auto",
        "自動": "auto",
    }

    device = next((device_aliases[word] for word in words if word in device_aliases), None)
    mode = next((mode_aliases[word] for word in words if word in mode_aliases), None)

    if device and mode:
        return device, mode

    for alias, parsed_device in device_aliases.items():
        if alias in normalized:
            for mode_alias, parsed_mode in mode_aliases.items():
                if mode_alias in normalized:
                    return parsed_device, parsed_mode

    return None


def handle_command(text: str, base_url: str | None = None):
    normalized_text = text.strip().lower()
    language = "zh" if is_chinese_text(text) else "en"

    control_command = parse_control_command(text)
    if control_command:
        device, mode = control_command
        return update_remote_control(device, mode, language)

    if contains_keyword(normalized_text, {"help", "commands", "command", "menu", "指令", "幫助"}):
        return build_help_reply(language)
    if contains_keyword(normalized_text, {"watering record", "澆水紀錄"}):
        return build_latest_watering_reply(language)
    if contains_keyword(normalized_text, {"trend", "趨勢"}):
        return build_trend_messages(language, base_url)
    if contains_keyword(normalized_text, {"photo", "拍照"}):
        flash_enabled = parse_camera_flash_enabled(text)
        return build_camera_messages(language, flash_enabled)
    if contains_keyword(normalized_text, {"summary", "摘要"}):
        return build_summary_reply(language)
    if contains_keyword(normalized_text, {"control mode", "控制模式"}):
        return build_control_reply(language)
    if contains_keyword(normalized_text, {"status", "狀態"}):
        return build_current_status_reply(language)

    return build_help_reply(language)


def normalize_public_base_url(base_url: str):
    normalized = base_url.strip().rstrip("/")
    if normalized.endswith("/webhook"):
        normalized = normalized[: -len("/webhook")]
    return normalized


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.get("/trend-images/{image_name}")
def get_trend_chart(image_name: str):
    if Path(image_name).name != image_name:
        raise HTTPException(status_code=404, detail="Trend image not found")

    image_path = TREND_IMAGE_DIR / image_name
    if image_path.suffix != ".png" or not image_path.is_file():
        raise HTTPException(status_code=404, detail="Trend image not found")

    return FileResponse(
        image_path,
        media_type="image/png",
        headers={"Cache-Control": "public, max-age=3600"},
    )


@app.post("/webhook")
async def line_webhook(
    request: FastAPIRequest,
    x_line_signature: str | None = Header(default=None),
):
    body = await request.body()
    verify_line_signature(body, x_line_signature)

    payload = json.loads(body.decode("utf-8"))

    for event in payload.get("events", []):
        if event.get("type") != "message":
            continue
        if event.get("message", {}).get("type") != "text":
            continue

        reply_token = event.get("replyToken")
        text = event.get("message", {}).get("text", "")

        if reply_token:
            try:
                base_url = normalize_public_base_url(
                    settings.line_bot_base_url or str(request.base_url)
                )
                reply_to_line(reply_token, handle_command(text, base_url))
            except RuntimeError as exc:
                raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {"status": "ok"}
