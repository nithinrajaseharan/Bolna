# OpenAI Status Page Monitor

Efficient, event-based monitoring solution that automatically tracks and logs service updates from the OpenAI Status Page.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python status_monitor.py
```

## Output Example

```
[2025-11-03 14:32:00] Product: OpenAI API - Chat Completions
Status: Degraded Performance
Message: We are investigating reports of degraded performance for Chat Completions API
--------------------------------------------------------------------------------
```

## How It Works

- **Efficient Polling**: Uses HTTP conditional requests (ETag) to minimize bandwidth
- **Event-Based**: Only reports new/updated incidents
- **Scalable**: Built with async I/O to monitor 100+ status pages concurrently
- **Smart Detection**: Tracks state changes via hashing to avoid duplicates

Press Ctrl+C to stop monitoring.
