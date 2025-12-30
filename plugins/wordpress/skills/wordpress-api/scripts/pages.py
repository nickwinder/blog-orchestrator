#!/usr/bin/env python3
"""
WordPress Pages Management via REST API

Static pages management including create, update, list, delete, and get operations.
Pages are similar to posts but typically used for non-chronological content.

USAGE:
    # Create a page
    python3 pages.py create --title "About Us" --content "<p>About our site</p>" --status publish

    # Update a page
    python3 pages.py update --page-id 123 --title "Updated Title"

    # Get page details
    python3 pages.py get --page-id 123

    # List all pages
    python3 pages.py list --status publish --limit 10

    # Delete a page
    python3 pages.py delete --page-id 123
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional
import requests

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))
from env_loader import get_wordpress_credentials


class WordPressPageManager:
    """Manage WordPress pages via REST API"""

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

    def create_page(
        self,
        title: str,
        content: str,
        status: str = 'draft',
        parent_id: Optional[int] = None,
        template: Optional[str] = None,
        seo_title: Optional[str] = None,
        seo_description: Optional[str] = None,
        verbose: bool = False
    ) -> Optional[Dict]:
        """Create a new page"""

        page_data = {
            'title': title,
            'content': content,
            'status': status
        }

        if parent_id:
            page_data['parent'] = parent_id
        if template:
            page_data['template'] = template
        if seo_title:
            page_data['yoast_meta_title'] = seo_title
        if seo_description:
            page_data['yoast_meta_description'] = seo_description

        try:
            response = requests.post(
                f"{self.api_base}/pages",
                headers=self.get_auth_headers(),
                json=page_data,
                timeout=30
            )

            if response.status_code == 201:
                page = response.json()
                print(f"✓ Created page {page['id']}: {page['title']['rendered']}")
                print(f"  URL: {page['link']}")
                print(f"  Status: {page['status']}")

                if verbose:
                    print(f"\nPage details:")
                    print(json.dumps(page, indent=2))

                return page
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error creating page: {e}")
            return None

    def update_page(
        self,
        page_id: int,
        title: Optional[str] = None,
        content: Optional[str] = None,
        status: Optional[str] = None,
        parent_id: Optional[int] = None,
        template: Optional[str] = None,
        seo_title: Optional[str] = None,
        seo_description: Optional[str] = None,
        verbose: bool = False
    ) -> Optional[Dict]:
        """Update an existing page"""

        page_data = {}

        if title:
            page_data['title'] = title
        if content:
            page_data['content'] = content
        if status:
            page_data['status'] = status
        if parent_id is not None:
            page_data['parent'] = parent_id
        if template:
            page_data['template'] = template
        if seo_title:
            page_data['yoast_meta_title'] = seo_title
        if seo_description:
            page_data['yoast_meta_description'] = seo_description

        if not page_data:
            print("⚠️  Warning: No fields to update")
            return None

        try:
            response = requests.post(
                f"{self.api_base}/pages/{page_id}",
                headers=self.get_auth_headers(),
                json=page_data,
                timeout=30
            )

            if response.status_code == 200:
                page = response.json()
                print(f"✓ Updated page {page['id']}: {page['title']['rendered']}")
                print(f"  URL: {page['link']}")
                print(f"  Status: {page['status']}")

                if verbose:
                    print(f"\nPage details:")
                    print(json.dumps(page, indent=2))

                return page
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error updating page: {e}")
            return None

    def get_page(self, page_id: int, format: str = 'json') -> Optional[Dict]:
        """Get a single page"""

        try:
            response = requests.get(
                f"{self.api_base}/pages/{page_id}",
                headers=self.get_auth_headers(),
                timeout=10
            )

            if response.status_code == 200:
                page = response.json()
                self._print_page(page, format)
                return page
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error fetching page: {e}")
            return None

    def _print_page(self, page: Dict, format: str):
        """Print page in specified format"""
        if format == 'json':
            print(json.dumps(page, indent=2))
        elif format == 'text':
            print(f"\nPage {page['id']}: {page['title']['rendered']}\n")
            print(f"Status: {page['status']}")
            print(f"Parent ID: {page.get('parent', 'N/A')}")
            print(f"Template: {page.get('template', 'N/A')}")
            print(f"URL: {page['link']}")
            print(f"Date: {page['date']}")
            print(f"\nContent:\n{page['content']['rendered']}\n")

    def list_pages(
        self,
        status: str = 'publish',
        limit: int = 20,
        offset: int = 0,
        parent_id: Optional[int] = None
    ) -> List[Dict]:
        """List pages"""

        params = {
            'per_page': limit,
            'offset': offset,
            'status': status
        }

        if parent_id is not None:
            params['parent'] = parent_id

        try:
            response = requests.get(
                f"{self.api_base}/pages",
                params=params,
                headers=self.get_auth_headers(),
                timeout=30
            )

            if response.status_code == 200:
                pages = response.json()

                print(f"\nFound {len(pages)} pages:\n")
                for page in pages:
                    parent = f" (parent: {page['parent']})" if page.get('parent') else ""
                    print(f"ID: {page['id']}")
                    print(f"  Title: {page['title']['rendered']}")
                    print(f"  Status: {page['status']}")
                    print(f"  Date: {page['date']}{parent}")
                    print(f"  URL: {page['link']}")
                    print()

                return pages
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return []

        except Exception as e:
            print(f"✗ Error listing pages: {e}")
            return []

    def delete_page(self, page_id: int, force: bool = False) -> bool:
        """Delete a page"""

        params = {}
        if force:
            params['force'] = 'true'

        try:
            response = requests.delete(
                f"{self.api_base}/pages/{page_id}",
                params=params,
                headers=self.get_auth_headers(),
                timeout=30
            )

            if response.status_code == 200:
                if force:
                    print(f"✓ Permanently deleted page {page_id}")
                else:
                    print(f"✓ Moved page {page_id} to trash")
                return True
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return False

        except Exception as e:
            print(f"✗ Error deleting page: {e}")
            return False


def main():
    parser = argparse.ArgumentParser(
        description='WordPress Pages Management via REST API'
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Create command
    create_parser = subparsers.add_parser('create', help='Create a new page')
    create_parser.add_argument('--title', required=True, help='Page title')
    create_parser.add_argument('--content', required=True, help='Page content')
    create_parser.add_argument('--status', default='draft',
                              choices=['draft', 'publish', 'private'],
                              help='Page status')
    create_parser.add_argument('--parent-id', type=int, help='Parent page ID')
    create_parser.add_argument('--template', help='Page template')
    create_parser.add_argument('--seo-title', help='SEO meta title')
    create_parser.add_argument('--seo-description', help='SEO meta description')
    create_parser.add_argument('--verbose', action='store_true', help='Verbose output')

    # Update command
    update_parser = subparsers.add_parser('update', help='Update a page')
    update_parser.add_argument('--page-id', type=int, required=True, help='Page ID')
    update_parser.add_argument('--title', help='New page title')
    update_parser.add_argument('--content', help='New page content')
    update_parser.add_argument('--status',
                              choices=['draft', 'publish', 'private'],
                              help='Page status')
    update_parser.add_argument('--parent-id', type=int, help='Parent page ID')
    update_parser.add_argument('--template', help='Page template')
    update_parser.add_argument('--seo-title', help='SEO meta title')
    update_parser.add_argument('--seo-description', help='SEO meta description')
    update_parser.add_argument('--verbose', action='store_true', help='Verbose output')

    # Get command
    get_parser = subparsers.add_parser('get', help='Get a single page')
    get_parser.add_argument('--page-id', type=int, required=True, help='Page ID')
    get_parser.add_argument('--format', default='json',
                           choices=['json', 'text'],
                           help='Output format')

    # List command
    list_parser = subparsers.add_parser('list', help='List pages')
    list_parser.add_argument('--status', default='publish', help='Page status')
    list_parser.add_argument('--limit', type=int, default=20, help='Number of pages')
    list_parser.add_argument('--offset', type=int, default=0, help='Offset for pagination')
    list_parser.add_argument('--parent-id', type=int, help='Filter by parent page ID')

    # Delete command
    delete_parser = subparsers.add_parser('delete', help='Delete a page')
    delete_parser.add_argument('--page-id', type=int, required=True, help='Page ID')
    delete_parser.add_argument('--force', action='store_true',
                              help='Permanently delete (skip trash)')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    # Get WordPress credentials
    try:
        site_url, username, password = get_wordpress_credentials()
    except Exception as e:
        print(f"✗ Error loading WordPress credentials: {e}")
        sys.exit(1)

    manager = WordPressPageManager(site_url, username, password)

    # Execute command
    if args.command == 'create':
        manager.create_page(
            title=args.title,
            content=args.content,
            status=args.status,
            parent_id=args.parent_id,
            template=args.template,
            seo_title=args.seo_title,
            seo_description=args.seo_description,
            verbose=args.verbose
        )

    elif args.command == 'update':
        manager.update_page(
            page_id=args.page_id,
            title=args.title,
            content=args.content,
            status=args.status,
            parent_id=args.parent_id,
            template=args.template,
            seo_title=args.seo_title,
            seo_description=args.seo_description,
            verbose=args.verbose
        )

    elif args.command == 'get':
        manager.get_page(args.page_id, format=args.format)

    elif args.command == 'list':
        manager.list_pages(
            status=args.status,
            limit=args.limit,
            offset=args.offset,
            parent_id=args.parent_id
        )

    elif args.command == 'delete':
        manager.delete_page(args.page_id, force=args.force)


if __name__ == '__main__':
    main()
