# Soil Moisture LineBot

FastAPI webhook service for LINE Messaging API.

## Environment Variables

```text
LINE_CHANNEL_SECRET=your_line_channel_secret
LINE_CHANNEL_ACCESS_TOKEN=your_line_channel_access_token
LINE_BOT_BASE_URL=https://your-linebot-host
SOIL_API_BASE_URL=https://soilservice.zeabur.app
SOIL_API_ADMIN_TOKEN=your_soil_service_admin_token
```

`LINE_BOT_BASE_URL` must be the public HTTPS URL of this LineBot service. For
`trend`, `chart`, `趨勢`, and `圖表`, the bot stores a short-lived PNG chart and
replies with a LINE image message that points back to this service.

## Run Locally

```bash
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8001
```

## Webhook URL

After deploying this service, set the LINE webhook URL to:

```text
https://your-linebot-host/webhook
```

## Commands

```text
help
status
moisture
watering
control
pump on
pump off
pump auto
fan on
fan off
fan auto
濕度
狀態
澆水
遠端控制
水泵 開啟
水泵 關閉
水泵 自動
風扇 開啟
風扇 關閉
風扇 自動
```

Chinese commands return Chinese replies. English commands return English replies.
Control commands call the Soil API `/control` endpoint, so make sure the Service
deployment has the current API and database schema.

Photo replies use the Soil API processed image endpoint, so the returned image is
mirrored back to the correct orientation and lightly enhanced before LINE shows it.
