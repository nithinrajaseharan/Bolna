#!/usr/bin/env python3
"""
Multi-Provider Status Monitor Example

Demonstrates how to monitor multiple status pages concurrently.
This approach scales to 100+ providers efficiently using async I/O.
"""

import asyncio
from status_monitor import MultiProviderMonitor


async def main():
    """
    Monitor multiple status pages concurrently.
    
    This example shows how to monitor OpenAI and other major tech providers.
    The same approach scales to 100+ providers without performance issues.
    """
    
    # Define providers to monitor
    # Most major tech companies use statuspage.io
    providers = {
        'OpenAI': 'https://status.openai.com',
        'Anthropic': 'https://status.anthropic.com',
        'GitHub': 'https://www.githubstatus.com',
        'Stripe': 'https://status.stripe.com',
        'Twilio': 'https://status.twilio.com',
        'Atlassian': 'https://status.atlassian.com',
        'Vercel': 'https://www.vercel-status.com',
        'Cloudflare': 'https://www.cloudflarestatus.com',
        'Datadog': 'https://status.datadoghq.com',
        'PagerDuty': 'https://status.pagerduty.com',
        # Add as many as you need - the system scales efficiently
        # You could easily add 100+ providers here
    }
    
    print(f"Starting concurrent monitoring of {len(providers)} providers")
    print("=" * 80)
    
    # Create multi-provider monitor
    monitor = MultiProviderMonitor(
        providers=providers,
        poll_interval=30  # Check every 30 seconds
    )
    
    # Start monitoring all providers concurrently
    await monitor.monitor_all()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nMonitoring stopped")
