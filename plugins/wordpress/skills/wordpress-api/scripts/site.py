#!/usr/bin/env python3
"""
WordPress Site Operations via REST API

Get site statistics, settings, version info, and test API connectivity.

USAGE:
    # Get site statistics
    python3 site.py stats

    # Get site settings
    python3 site.py settings

    # Get WordPress version
    python3 site.py version

    # Test API connection
    python3 site.py test
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, Optional
import requests

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))
from env_loader import get_wordpress_credentials


class WordPressSiteManager:
    """Manage WordPress site operations via REST API"""

    def __init__(self, site_url: str, username: str, password: str):
        self.site_url = site_url.rstrip('/')
        self.username = username
        self.password = password
        self.api_base = f"{self.site_url}/wp-json/wp/v2"

    def get_auth_headers(self) -> dict:
        """Get authentication headers for WordPress REST API"""
        import base64
        credentials = base64.b64encode(
            f"{self.username}:{self.password}".encode()
        ).decode()
        return {
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/json"
        }

    def get_stats(self) -> Optional[Dict]:
        """Get site statistics"""

        stats = {
            'site_url': self.site_url,
            'posts': 0,
            'pages': 0,
            'media': 0,
            'categories': 0,
            'tags': 0,
            'comments': 0,
            'users': 0
        }

        try:
            # Get posts count
            response = requests.get(
                f"{self.api_base}/posts",
                params={'per_page': 1, 'status': 'any'},
                headers=self.get_auth_headers(),
                timeout=10
            )
            if response.status_code == 200:
                total = response.headers.get('X-WP-Total')
                if total:
                    stats['posts'] = int(total)

            # Get pages count
            response = requests.get(
                f"{self.api_base}/pages",
                params={'per_page': 1, 'status': 'any'},
                headers=self.get_auth_headers(),
                timeout=10
            )
            if response.status_code == 200:
                total = response.headers.get('X-WP-Total')
                if total:
                    stats['pages'] = int(total)

            # Get media count
            response = requests.get(
                f"{self.api_base}/media",
                params={'per_page': 1},
                headers=self.get_auth_headers(),
                timeout=10
            )
            if response.status_code == 200:
                total = response.headers.get('X-WP-Total')
                if total:
                    stats['media'] = int(total)

            # Get categories count
            response = requests.get(
                f"{self.api_base}/categories",
                params={'per_page': 1},
                headers=self.get_auth_headers(),
                timeout=10
            )
            if response.status_code == 200:
                total = response.headers.get('X-WP-Total')
                if total:
                    stats['categories'] = int(total)

            # Get tags count
            response = requests.get(
                f"{self.api_base}/tags",
                params={'per_page': 1},
                headers=self.get_auth_headers(),
                timeout=10
            )
            if response.status_code == 200:
                total = response.headers.get('X-WP-Total')
                if total:
                    stats['tags'] = int(total)

            # Get comments count
            response = requests.get(
                f"{self.api_base}/comments",
                params={'per_page': 1},
                headers=self.get_auth_headers(),
                timeout=10
            )
            if response.status_code == 200:
                total = response.headers.get('X-WP-Total')
                if total:
                    stats['comments'] = int(total)

            # Get users count
            response = requests.get(
                f"{self.api_base}/users",
                params={'per_page': 1},
                headers=self.get_auth_headers(),
                timeout=10
            )
            if response.status_code == 200:
                total = response.headers.get('X-WP-Total')
                if total:
                    stats['users'] = int(total)

            # Print stats
            print("\n📊 Site Statistics\n")
            print(f"Site URL: {stats['site_url']}")
            print(f"\nContent:")
            print(f"  Posts: {stats['posts']}")
            print(f"  Pages: {stats['pages']}")
            print(f"  Media: {stats['media']}")
            print(f"\nTaxonomies:")
            print(f"  Categories: {stats['categories']}")
            print(f"  Tags: {stats['tags']}")
            print(f"\nEngagement:")
            print(f"  Comments: {stats['comments']}")
            print(f"  Users: {stats['users']}")
            print()

            return stats

        except Exception as e:
            print(f"✗ Error getting site statistics: {e}")
            return None

    def get_settings(self) -> Optional[Dict]:
        """Get site settings"""

        try:
            # Note: Settings endpoint requires authentication
            response = requests.get(
                f"{self.site_url}/wp-json",
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()

                print("\n⚙️  Site Settings\n")
                print(f"Name: {data.get('name', 'N/A')}")
                print(f"Description: {data.get('description', 'N/A')}")
                print(f"URL: {data.get('url', 'N/A')}")
                print(f"Home: {data.get('home', 'N/A')}")
                print(f"GMT Offset: {data.get('gmt_offset', 'N/A')}")
                print(f"Timezone: {data.get('timezone_string', 'N/A')}")

                if 'namespaces' in data:
                    print(f"\nAPI Namespaces: {', '.join(data['namespaces'])}")

                print()

                return data
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error getting site settings: {e}")
            return None

    def get_version(self) -> Optional[str]:
        """Get WordPress version"""

        try:
            response = requests.get(
                f"{self.site_url}/wp-json",
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()

                # Try to get version from various possible locations
                version = None

                # Check for version in routes
                if 'routes' in data:
                    routes = data['routes']
                    if '/wp/v2' in routes:
                        version_info = routes['/wp/v2']
                        if isinstance(version_info, dict):
                            version = version_info.get('namespace', 'wp/v2')

                # Fallback to namespace check
                if not version and 'namespaces' in data:
                    wp_namespaces = [ns for ns in data['namespaces'] if ns.startswith('wp/v')]
                    if wp_namespaces:
                        version = wp_namespaces[0]

                print(f"\n🔧 WordPress Version\n")
                if version:
                    print(f"API Version: {version}")
                else:
                    print("Version information not available via public API")

                print(f"Site: {self.site_url}")
                print()

                return version
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error getting WordPress version: {e}")
            return None

    def test_connection(self) -> bool:
        """Test API connection and authentication"""

        print("\n🔍 Testing WordPress REST API Connection\n")
        print(f"Site URL: {self.site_url}")
        print(f"Username: {self.username}")
        print()

        # Test 1: Public API access
        print("Test 1: Public API Access")
        try:
            response = requests.get(
                f"{self.site_url}/wp-json",
                timeout=10
            )
            if response.status_code == 200:
                print("  ✓ Public API is accessible")
            else:
                print(f"  ✗ Public API returned status {response.status_code}")
                return False
        except Exception as e:
            print(f"  ✗ Cannot reach public API: {e}")
            return False

        # Test 2: Authentication
        print("\nTest 2: Authentication")
        try:
            response = requests.get(
                f"{self.api_base}/users/me",
                headers=self.get_auth_headers(),
                timeout=10
            )
            if response.status_code == 200:
                user = response.json()
                print(f"  ✓ Authenticated as: {user.get('name')} (ID: {user.get('id')})")
            else:
                print(f"  ✗ Authentication failed: Status {response.status_code}")
                print(f"  Response: {response.text}")
                return False
        except Exception as e:
            print(f"  ✗ Authentication error: {e}")
            return False

        # Test 3: Posts endpoint
        print("\nTest 3: Posts Endpoint")
        try:
            response = requests.get(
                f"{self.api_base}/posts",
                params={'per_page': 1},
                headers=self.get_auth_headers(),
                timeout=10
            )
            if response.status_code == 200:
                total = response.headers.get('X-WP-Total', '0')
                print(f"  ✓ Posts endpoint accessible ({total} total posts)")
            else:
                print(f"  ✗ Posts endpoint returned status {response.status_code}")
                return False
        except Exception as e:
            print(f"  ✗ Posts endpoint error: {e}")
            return False

        # Test 4: Media endpoint
        print("\nTest 4: Media Endpoint")
        try:
            response = requests.get(
                f"{self.api_base}/media",
                params={'per_page': 1},
                headers=self.get_auth_headers(),
                timeout=10
            )
            if response.status_code == 200:
                total = response.headers.get('X-WP-Total', '0')
                print(f"  ✓ Media endpoint accessible ({total} total items)")
            else:
                print(f"  ✗ Media endpoint returned status {response.status_code}")
                return False
        except Exception as e:
            print(f"  ✗ Media endpoint error: {e}")
            return False

        print("\n✅ All tests passed! WordPress REST API is fully functional.\n")
        return True


def main():
    parser = argparse.ArgumentParser(
        description='WordPress Site Operations via REST API'
    )

    parser.add_argument(
        'command',
        choices=['stats', 'settings', 'version', 'test'],
        help='Command to execute'
    )

    args = parser.parse_args()

    # Get WordPress credentials
    try:
        site_url, username, password = get_wordpress_credentials()
    except Exception as e:
        print(f"✗ Error loading WordPress credentials: {e}")
        sys.exit(1)

    manager = WordPressSiteManager(site_url, username, password)

    # Execute command
    if args.command == 'stats':
        manager.get_stats()
    elif args.command == 'settings':
        manager.get_settings()
    elif args.command == 'version':
        manager.get_version()
    elif args.command == 'test':
        if not manager.test_connection():
            sys.exit(1)


if __name__ == '__main__':
    main()
