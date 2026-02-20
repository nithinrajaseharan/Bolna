# OpenAI Status Page Monitor

An efficient, event-based status page monitoring solution that automatically tracks and logs service updates from the OpenAI Status Page.

## Features

- **Efficient Polling**: Uses HTTP conditional requests (ETag/If-Modified-Since) to minimize bandwidth
- **Event-Based Detection**: Tracks state changes to report only new incidents and updates
- **Scalable Architecture**: Built with async I/O to monitor 100+ status pages concurrently
- **Real-Time Updates**: Detects new incidents, outages, and degradation events
- **Component Tracking**: Monitors individual API components (Chat Completions, Assistants, etc.)

## How It Works

The solution uses an efficient approach that scales well:

1. **Statuspage.io API**: Leverages OpenAI's status page API (powered by Atlassian Statuspage)
2. **Conditional Requests**: Uses ETag headers to fetch data only when changes occur
3. **State Tracking**: Maintains local state to detect new incidents and updates
4. **Async I/O**: Uses Python's asyncio and aiohttp for concurrent monitoring
5. **Change Detection**: Hashes incident updates to detect even minor changes

This approach is far more efficient than naive polling because:
- Uses HTTP 304 (Not Modified) responses when nothing changed
- Minimal bandwidth usage through conditional requests
- Scales to monitor many providers concurrently with async I/O
- Only processes and reports actual changes

## Installation

1. Install Python 3.8 or higher

2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage (Single Provider)

Monitor OpenAI status page:

```bash
python status_monitor.py
```

This will start monitoring the OpenAI status page and print updates like:

```
[2025-11-03 14:32:00] Product: OpenAI API - Chat Completions
Status: Degraded Performance
Message: We are investigating reports of degraded performance for Chat Completions API
--------------------------------------------------------------------------------
```

### Advanced Usage (Multiple Providers)

To monitor multiple status pages concurrently, use the example script:

```bash
python multi_provider_example.py
```

### Customizing Poll Interval

Edit the `poll_interval` parameter in the script (default: 30 seconds):

```python
monitor = StatusPageMonitor(
    status_page_url='https://status.openai.com',
    poll_interval=60  # Check every 60 seconds
)
```

## Architecture

### Key Components

1. **StatusPageMonitor**: Core monitoring class that:
   - Fetches data from Statuspage.io API
   - Uses conditional requests for efficiency
   - Tracks state changes
   - Parses and reports updates

2. **MultiProviderMonitor**: Wrapper for monitoring multiple providers concurrently

3. **StatusUpdate**: Data class representing a status event

### Why This Approach Scales

- **Async I/O**: Can monitor 100+ providers without blocking
- **HTTP Caching**: Conditional requests reduce bandwidth by ~95% when no changes
- **Efficient State Management**: In-memory tracking with minimal overhead
- **Connection Pooling**: aiohttp reuses connections for better performance

## API Endpoints Used

The script uses the Statuspage.io v2 API:

- `/api/v2/incidents.json` - Active and recent incidents
- `/api/v2/components.json` - Component status (API services)
- `/api/v2/status.json` - Overall status

## Extending to Other Providers

To add more providers (Anthropic, Google Cloud, AWS, etc.):

1. Check if they use Statuspage.io (most do)
2. Add their URL to the providers list:

```python
providers = {
    'OpenAI': 'https://status.openai.com',
    'Anthropic': 'https://status.anthropic.com',
    'Stripe': 'https://status.stripe.com',
    # Add more...
}

monitor = MultiProviderMonitor(providers, poll_interval=30)
await monitor.monitor_all()
```

## Output Format

Each status update includes:
- **Timestamp**: When the update was posted
- **Product**: Affected service/component
- **Status**: Current status (Investigating, Degraded, Outage, etc.)
- **Message**: Description of the issue

## Notes

- The script runs continuously until interrupted (Ctrl+C)
- Initial run will show current active incidents
- Subsequent runs only show new/updated incidents
- No data persistence - state is maintained in memory

## License

MIT License

## Contact

For questions or issues, contact: be+submissions@bolna.ai
