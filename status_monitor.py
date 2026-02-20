#!/usr/bin/env python3
"""
OpenAI Status Page Monitor
An efficient, event-based status page monitoring solution that scales to 100+ providers.

Uses:
- Async I/O for concurrent monitoring of multiple status pages
- HTTP conditional requests (ETag) to minimize bandwidth
- State tracking to detect and report only new incidents
"""

import asyncio
import aiohttp
import json
from datetime import datetime
from typing import Dict, Set, Optional, List
from dataclasses import dataclass, asdict
import hashlib


@dataclass
class StatusUpdate:
    """Represents a status update event"""
    timestamp: str
    product: str
    status: str
    message: str
    incident_id: str
    
    def __hash__(self):
        return hash((self.incident_id, self.message))


class StatusPageMonitor:
    """
    Efficient status page monitor using async I/O and conditional requests.
    Scales to monitor 100+ status pages concurrently.
    """
    
    def __init__(self, status_page_url: str, poll_interval: int = 30):
        """
        Initialize the monitor.
        
        Args:
            status_page_url: Base URL of the status page (e.g., 'https://status.openai.com')
            poll_interval: Seconds between checks (default: 30)
        """
        self.status_page_url = status_page_url.rstrip('/')
        self.api_url = f"{self.status_page_url}/api/v2/status.json"
        self.incidents_url = f"{self.status_page_url}/api/v2/incidents.json"
        self.components_url = f"{self.status_page_url}/api/v2/components.json"
        self.poll_interval = poll_interval
        
        # State tracking for efficient change detection
        self.etag: Optional[str] = None
        self.last_modified: Optional[str] = None
        self.seen_incidents: Set[str] = set()
        self.component_status: Dict[str, str] = {}
        self.incident_updates: Dict[str, str] = {}  # incident_id -> last update hash
        
    async def fetch_with_conditional_request(
        self, 
        session: aiohttp.ClientSession, 
        url: str
    ) -> Optional[Dict]:
        """
        Fetch URL with conditional request headers (ETag, If-Modified-Since).
        Returns None if no changes (304 Not Modified).
        """
        headers = {}
        if self.etag:
            headers['If-None-Match'] = self.etag
        if self.last_modified:
            headers['If-Modified-Since'] = self.last_modified
            
        try:
            async with session.get(url, headers=headers, timeout=10) as response:
                # 304 Not Modified - no changes
                if response.status == 304:
                    return None
                    
                # Update cache headers
                self.etag = response.headers.get('ETag')
                self.last_modified = response.headers.get('Last-Modified')
                
                if response.status == 200:
                    return await response.json()
                else:
                    print(f"Error: HTTP {response.status} from {url}")
                    return None
                    
        except asyncio.TimeoutError:
            print(f"Timeout fetching {url}")
            return None
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return None
    
    async def fetch_data(self, session: aiohttp.ClientSession) -> Optional[Dict]:
        """Fetch current status and incidents data"""
        # Fetch both status and incidents concurrently
        tasks = [
            self.fetch_with_conditional_request(session, self.incidents_url),
            session.get(self.components_url, timeout=10)
        ]
        
        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            incidents_data = results[0] if not isinstance(results[0], Exception) else None
            
            if isinstance(results[1], Exception):
                components_data = None
            else:
                components_response = results[1]
                if components_response.status == 200:
                    components_data = await components_response.json()
                else:
                    components_data = None
                    
            return {
                'incidents': incidents_data,
                'components': components_data
            }
            
        except Exception as e:
            print(f"Error fetching data: {e}")
            return None
    
    def parse_incidents(self, data: Dict) -> List[StatusUpdate]:
        """Parse incidents and generate status updates for new/changed incidents"""
        updates = []
        
        if not data or not data.get('incidents'):
            return updates
            
        incidents_data = data['incidents']
        if not incidents_data or 'incidents' not in incidents_data:
            return updates
            
        for incident in incidents_data.get('incidents', []):
            incident_id = incident.get('id')
            incident_name = incident.get('name', 'Unknown Incident')
            incident_status = incident.get('status', 'unknown')
            
            # Get the latest update
            updates_list = incident.get('incident_updates', [])
            if not updates_list:
                continue
                
            latest_update = updates_list[0]  # Most recent update first
            update_message = latest_update.get('body', 'No message')
            updated_at = latest_update.get('updated_at', datetime.now().isoformat())
            
            # Create a hash of this update to detect changes
            update_hash = hashlib.md5(
                f"{incident_id}:{update_message}".encode()
            ).hexdigest()
            
            # Check if this is a new incident or updated incident
            if incident_id not in self.seen_incidents or \
               self.incident_updates.get(incident_id) != update_hash:
                
                # Get affected components
                affected_components = incident.get('components', [])
                if affected_components:
                    for component in affected_components:
                        component_name = component.get('name', 'Unknown Component')
                        
                        update = StatusUpdate(
                            timestamp=self._format_timestamp(updated_at),
                            product=f"OpenAI API - {component_name}",
                            status=self._format_status(incident_status),
                            message=update_message,
                            incident_id=incident_id
                        )
                        updates.append(update)
                else:
                    # No specific component, use incident name
                    update = StatusUpdate(
                        timestamp=self._format_timestamp(updated_at),
                        product=f"OpenAI API - {incident_name}",
                        status=self._format_status(incident_status),
                        message=update_message,
                        incident_id=incident_id
                    )
                    updates.append(update)
                
                # Mark as seen
                self.seen_incidents.add(incident_id)
                self.incident_updates[incident_id] = update_hash
        
        return updates
    
    def parse_components(self, data: Dict) -> List[StatusUpdate]:
        """Parse component status changes"""
        updates = []
        
        if not data or not data.get('components'):
            return updates
            
        components_data = data['components']
        if not components_data or 'components' not in components_data:
            return updates
        
        for component in components_data.get('components', []):
            component_id = component.get('id')
            component_name = component.get('name', 'Unknown Component')
            status = component.get('status', 'operational')
            
            # Check if status changed
            previous_status = self.component_status.get(component_id)
            if previous_status and previous_status != status and status != 'operational':
                # Status degraded
                update = StatusUpdate(
                    timestamp=self._format_timestamp(datetime.now().isoformat()),
                    product=f"OpenAI API - {component_name}",
                    status=self._format_status(status),
                    message=f"Component status changed from {previous_status} to {status}",
                    incident_id=f"component_{component_id}"
                )
                updates.append(update)
            
            # Update tracked status
            self.component_status[component_id] = status
        
        return updates
    
    def _format_timestamp(self, iso_timestamp: str) -> str:
        """Format ISO timestamp to readable format"""
        try:
            dt = datetime.fromisoformat(iso_timestamp.replace('Z', '+00:00'))
            return dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    def _format_status(self, status: str) -> str:
        """Format status string for display"""
        status_map = {
            'investigating': 'Incident - Investigating',
            'identified': 'Incident - Identified',
            'monitoring': 'Incident - Monitoring',
            'resolved': 'Incident - Resolved',
            'postmortem': 'Incident - Postmortem',
            'degraded_performance': 'Degraded Performance',
            'partial_outage': 'Partial Outage',
            'major_outage': 'Major Outage',
            'under_maintenance': 'Under Maintenance',
            'operational': 'Operational'
        }
        return status_map.get(status, status.replace('_', ' ').title())
    
    def print_update(self, update: StatusUpdate):
        """Print a status update to console"""
        print(f"[{update.timestamp}] Product: {update.product}")
        print(f"Status: {update.status}")
        print(f"Message: {update.message}")
        print("-" * 80)
    
    async def monitor(self):
        """Main monitoring loop"""
        print(f"Starting monitoring of {self.status_page_url}")
        print(f"Poll interval: {self.poll_interval} seconds")
        print("=" * 80)
        
        async with aiohttp.ClientSession() as session:
            while True:
                try:
                    # Fetch latest data
                    data = await self.fetch_data(session)
                    
                    if data:
                        # Check for incident updates
                        incident_updates = self.parse_incidents(data)
                        for update in incident_updates:
                            self.print_update(update)
                        
                        # Check for component status changes
                        component_updates = self.parse_components(data)
                        for update in component_updates:
                            self.print_update(update)
                    
                    # Wait before next poll
                    await asyncio.sleep(self.poll_interval)
                    
                except KeyboardInterrupt:
                    print("\nMonitoring stopped by user")
                    break
                except Exception as e:
                    print(f"Error in monitoring loop: {e}")
                    await asyncio.sleep(self.poll_interval)


class MultiProviderMonitor:
    """
    Monitor multiple status pages concurrently.
    Demonstrates scalability to 100+ providers.
    """
    
    def __init__(self, providers: Dict[str, str], poll_interval: int = 30):
        """
        Initialize multi-provider monitor.
        
        Args:
            providers: Dict mapping provider names to status page URLs
            poll_interval: Seconds between checks
        """
        self.monitors = {
            name: StatusPageMonitor(url, poll_interval)
            for name, url in providers.items()
        }
    
    async def monitor_all(self):
        """Monitor all providers concurrently"""
        tasks = [
            monitor.monitor()
            for monitor in self.monitors.values()
        ]
        await asyncio.gather(*tasks)


async def main():
    """Main entry point"""
    # Single provider monitoring (OpenAI)
    monitor = StatusPageMonitor(
        status_page_url='https://status.openai.com',
        poll_interval=30  # Check every 30 seconds
    )
    
    await monitor.monitor()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nMonitoring stopped")
