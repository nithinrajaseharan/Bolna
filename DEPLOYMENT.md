# Deployment Guide

## Quick Start

1. **Install Python** (3.8 or higher)
   ```bash
   python --version  # Verify installation
   ```

2. **Install dependencies**
   ```bash
   cd Bolna
   pip install -r requirements.txt
   ```

3. **Test the connection**
   ```bash
   python test_connection.py
   ```

4. **Run the monitor**
   ```bash
   python status_monitor.py
   ```

## Deployment Options

### Option 1: Local Development
Run directly on your machine:
```bash
python status_monitor.py
```

### Option 2: Background Process (Linux/Mac)
Use `nohup` or `screen`:
```bash
nohup python status_monitor.py > status_monitor.log 2>&1 &
```

### Option 3: Systemd Service (Linux Production)

Create `/etc/systemd/system/status-monitor.service`:
```ini
[Unit]
Description=OpenAI Status Monitor
After=network.target

[Service]
Type=simple
User=www-data
WorkingDirectory=/path/to/Bolna
ExecStart=/usr/bin/python3 status_monitor.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:
```bash
sudo systemctl enable status-monitor
sudo systemctl start status-monitor
sudo systemctl status status-monitor
```

### Option 4: Docker Container

Create `Dockerfile`:
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
CMD ["python", "status_monitor.py"]
```

Build and run:
```bash
docker build -t status-monitor .
docker run -d --name status-monitor status-monitor
docker logs -f status-monitor
```

### Option 5: Cloud Hosting

#### AWS EC2
1. Launch a t2.micro instance (Free Tier)
2. SSH into the instance
3. Install Python and dependencies
4. Run with systemd or as background process

#### Heroku
Create `Procfile`:
```
worker: python status_monitor.py
```

Deploy:
```bash
git init
heroku create
git push heroku main
heroku ps:scale worker=1
```

#### Google Cloud Run
Deploy as a long-running service:
```bash
gcloud run deploy status-monitor \
  --source . \
  --region us-central1 \
  --allow-unauthenticated
```

#### DigitalOcean App Platform
1. Create new app from GitHub repo
2. Select "Worker" as app type
3. Set run command: `python status_monitor.py`

## Monitoring the Monitor

### Health Checks
Add a simple HTTP server for health checks:

```python
from aiohttp import web

async def health_check(request):
    return web.Response(text="OK")

app = web.Application()
app.router.add_get('/health', health_check)
web.run_app(app, port=8080)
```

### Logging
Redirect output to a file:
```bash
python status_monitor.py > logs/status.log 2>&1
```

Or modify the script to use Python's logging module.

### Notifications
Integrate with:
- Slack webhooks
- Email (SMTP)
- PagerDuty
- Discord webhooks
- Telegram bot

Example Slack integration:
```python
import aiohttp

async def send_slack_notification(update: StatusUpdate):
    webhook_url = "YOUR_SLACK_WEBHOOK_URL"
    payload = {
        "text": f"🚨 {update.product}\n{update.status}\n{update.message}"
    }
    async with aiohttp.ClientSession() as session:
        await session.post(webhook_url, json=payload)
```

## Scaling to 100+ Providers

The current architecture handles this efficiently:

1. **Use multi_provider_example.py** as a starting point
2. **Add providers to config.json**
3. **Adjust poll intervals** based on importance
4. **Monitor resource usage**: Each provider uses ~1-2MB RAM
5. **Consider load balancing** if monitoring 500+ providers

## Cost Estimates

### Hosting Costs
- **Self-hosted**: Free (use existing infrastructure)
- **AWS t2.micro**: ~$8/month (Free Tier: $0)
- **DigitalOcean Droplet**: $4-6/month
- **Heroku Hobby**: $7/month
- **Docker on VPS**: $5/month

### Bandwidth
- ~1KB per request with ETag (when no changes)
- ~10-50KB per request when changes occur
- Monthly: <1GB for single provider @ 30s interval
- Scales linearly with number of providers

## Troubleshooting

### Connection Errors
```bash
# Test connectivity
curl https://status.openai.com/api/v2/incidents.json
```

### Import Errors
```bash
# Reinstall dependencies
pip install --upgrade -r requirements.txt
```

### Rate Limiting
If you hit rate limits, increase poll_interval:
```python
poll_interval=60  # Check every minute instead of 30s
```

## Security Considerations

1. **No credentials required** - Public API endpoints
2. **Read-only access** - No write operations
3. **Network security** - Use HTTPS only
4. **Input validation** - Already implemented in code
5. **Resource limits** - Set timeouts on all requests

## Performance Optimization

Current optimizations:
- ✓ HTTP conditional requests (ETag)
- ✓ Connection pooling (aiohttp)
- ✓ Async I/O (asyncio)
- ✓ State-based change detection

Future optimizations (if needed):
- Redis for persistent state
- Webhook subscriptions (if provider supports)
- GraphQL subscriptions (if available)
- Server-Sent Events (SSE)

## Maintenance

### Update Dependencies
```bash
pip install --upgrade -r requirements.txt
```

### Backup State
The current implementation uses in-memory state. For persistence:
```python
import json

# Save state
with open('state.json', 'w') as f:
    json.dump({
        'seen_incidents': list(self.seen_incidents),
        'component_status': self.component_status
    }, f)

# Load state
with open('state.json', 'r') as f:
    state = json.load(f)
    self.seen_incidents = set(state['seen_incidents'])
    self.component_status = state['component_status']
```

## Support

For questions or issues:
- Email: be+submissions@bolna.ai
- Check logs for error messages
- Verify API endpoints are accessible
- Test with `test_connection.py`
