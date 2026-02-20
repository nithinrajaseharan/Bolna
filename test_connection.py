#!/usr/bin/env python3
"""
Quick test script to verify the monitoring setup works correctly.
"""

import asyncio
import aiohttp
from status_monitor import StatusPageMonitor


async def test_openai_status():
    """Test fetching OpenAI status data"""
    print("Testing OpenAI Status Page API connection...")
    print("-" * 80)
    
    monitor = StatusPageMonitor(
        status_page_url='https://status.openai.com',
        poll_interval=30
    )
    
    async with aiohttp.ClientSession() as session:
        print("Fetching incidents...")
        data = await monitor.fetch_data(session)
        
        if data:
            print("✓ Successfully connected to OpenAI status page")
            
            if data.get('incidents'):
                incidents_data = data['incidents']
                if incidents_data and 'incidents' in incidents_data:
                    incidents = incidents_data['incidents']
                    print(f"✓ Found {len(incidents)} incidents")
                    
                    if incidents:
                        print("\nCurrent Incidents:")
                        for incident in incidents[:3]:  # Show first 3
                            print(f"  - {incident.get('name', 'Unknown')}")
                            print(f"    Status: {incident.get('status', 'unknown')}")
                    else:
                        print("✓ No active incidents (all systems operational)")
                else:
                    print("✓ No active incidents (all systems operational)")
            
            if data.get('components'):
                components_data = data['components']
                if components_data and 'components' in components_data:
                    components = components_data['components']
                    print(f"\n✓ Found {len(components)} components")
                    
                    print("\nKey Components:")
                    for component in components[:5]:  # Show first 5
                        name = component.get('name', 'Unknown')
                        status = component.get('status', 'unknown')
                        print(f"  - {name}: {status}")
            
            print("\n" + "=" * 80)
            print("✓ Test completed successfully!")
            print("You can now run: python status_monitor.py")
            
        else:
            print("✗ Failed to fetch data from OpenAI status page")
            print("Please check your internet connection and try again")


if __name__ == '__main__':
    try:
        asyncio.run(test_openai_status())
    except Exception as e:
        print(f"✗ Test failed with error: {e}")
