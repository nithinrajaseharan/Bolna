#!/usr/bin/env python3

import asyncio
import aiohttp
import json
from datetime import datetime
from typing import Dict, Set, Optional, List
from dataclasses import dataclass, asdict
import hashlib


@dataclass
class StatusUpdate:
    timestamp: str
    product: str
    status: str
    message: str
    incident_id: str
    
    def __hash__(self):
        return hash((self.incident_id, self.message))


class StatusPageMonitor:
    
    def __init__(self, status_page_url: str, poll_interval: int = 30):
        self.status_page_url = status_page_url.rstrip('/')
        self.api_url = f"{self.status_page_url}/api/v2/status.json"
        self.incidents_url = f"{self.status_page_url}/api/v2/incidents.json"
        self.components_url = f"{self.status_page_url}/api/v2/components.json"
        self.poll_interval = poll_interval
        
        self.etag: Optional[str] = None
        self.last_modified: Optional[str] = None
        self.seen_incidents: Set[str] = set()
        self.component_status: Dict[str, str] = {}
        self.incident_updates: Dict[str, str] = {}
        
    async def fetch_with_conditional_request(
        self, 
        session: aiohttp.ClientSession, 
        url: str
    ) -> Optional[Dict]:
        headers = {}
        if self.etag:
            headers['If-None-Match'] = self.etag
        if self.last_modified:
            headers['If-Modified-Since'] = self.last_modified
            
        try:
            async with session.get(url, headers=headers, timeout=10) as response:
                if response.status == 304:
                    return None
                    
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
            
            updates_list = incident.get('incident_updates', [])
            if not updates_list:
                continue
                
            latest_update = updates_list[0]
            update_message = latest_update.get('body', 'No message')
            updated_at = latest_update.get('updated_at', datetime.now().isoformat())
            
            update_hash = hashlib.md5(
                f"{incident_id}:{update_message}".encode()
            ).hexdigest()
            
            if incident_id not in self.seen_incidents or \
               self.incident_updates.get(incident_id) != update_hash:
                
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
                    update = StatusUpdate(
                        timestamp=self._format_timestamp(updated_at),
                        product=f"OpenAI API - {incident_name}",
                        status=self._format_status(incident_status),
                        message=update_message,
                        incident_id=incident_id
                    )
                    updates.append(update)
                
                self.seen_incidents.add(incident_id)
                self.incident_updates[incident_id] = update_hash
        
        return updates
    
    def parse_components(self, data: Dict) -> List[StatusUpdate]:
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
            
            previous_status = self.component_status.get(component_id)
            if previous_status and previous_status != status and status != 'operational':
                update = StatusUpdate(
                    timestamp=self._format_timestamp(datetime.now().isoformat()),
                    product=f"OpenAI API - {component_name}",
                    status=self._format_status(status),
                    message=f"Component status changed from {previous_status} to {status}",
                    incident_id=f"component_{component_id}"
                )
                updates.append(update)
            
            self.component_status[component_id] = status
        
        return updates
    
    def _format_timestamp(self, iso_timestamp: str) -> str:
        try:
            dt = datetime.fromisoformat(iso_timestamp.replace('Z', '+00:00'))
            return dt.strftime('%Y-%m-%d %H:%M:%S')
        except:
            return datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    def _format_status(self, status: str) -> str:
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
        print(f"[{update.timestamp}] Product: {update.product}")
        print(f"Status: {update.status}")
        print(f"Message: {update.message}")
        print("-" * 80)
    
    async def monitor(self):
        print(f"Starting monitoring of {self.status_page_url}")
        print(f"Poll interval: {self.poll_interval} seconds")
        print("=" * 80)
        
        async with aiohttp.ClientSession() as session:
            while True:
                try:
                    data = await self.fetch_data(session)
                    
                    if data:
                        incident_updates = self.parse_incidents(data)
                        for update in incident_updates:
                            self.print_update(update)
                        
                        component_updates = self.parse_components(data)
                        for update in component_updates:
                            self.print_update(update)
                    
                    await asyncio.sleep(self.poll_interval)
                    
                except KeyboardInterrupt:
                    print("\nMonitoring stopped by user")
                    break
                except Exception as e:
                    print(f"Error in monitoring loop: {e}")
                    await asyncio.sleep(self.poll_interval)


class MultiProviderMonitor:
    
    def __init__(self, providers: Dict[str, str], poll_interval: int = 30):
        self.monitors = {
            name: StatusPageMonitor(url, poll_interval)
            for name, url in providers.items()
        }
    
    async def monitor_all(self):
        tasks = [
            monitor.monitor()
            for monitor in self.monitors.values()
        ]
        await asyncio.gather(*tasks)


async def main():
    monitor = StatusPageMonitor(
        status_page_url='https://status.openai.com',
        poll_interval=30
    )
    
    await monitor.monitor()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nMonitoring stopped")
