#!/usr/bin/env python3
"""
Update Yoast SEO meta descriptions and titles via WordPress REST API

PREREQUISITES:
1. Install the wordpress-yoast-api-extension.php plugin on your WordPress site
2. Set up WordPress credentials in .env file

USAGE:
    # Update single post
    python3 update_yoast_meta.py --post-id 123 --meta-description "Your meta description"

    # Update from JSON file
    python3 update_yoast_meta.py --from-json meta_updates.json

    # Batch update multiple posts
    python3 update_yoast_meta.py --batch-update meta_updates.json

JSON Format for batch updates:
[
    {
        "post_id": 123,
        "url": "https://yourblog.com/post-slug/",
        "meta_description": "Your compelling meta description",
        "meta_title": "Your SEO Title (optional)",
        "focus_keyword": "zero drop shoes (optional)"
    }
]
"""

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional
import requests

# Add parent directory to path for env_loader
sys.path.insert(0, str(Path(__file__).parent))
from env_loader import get_wordpress_credentials


class YoastMetaUpdater:
    """Update Yoast SEO metadata via WordPress REST API"""

    def __init__(self, site_url: str, username: str, password: str):
        self.site_url = site_url.rstrip('/')
        self.username = username
        self.password = password
        self.api_base = f"{self.site_url}/wp-json/wp/v2"
        self.custom_api = f"{self.site_url}/wp-json/custom/v1"

    def get_auth_headers(self) -> dict:
        """Get authentication headers"""
        import base64
        credentials = base64.b64encode(
            f"{self.username}:{self.password}".encode()
        ).decode()
        return {
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/json"
        }

    def get_post_id_from_url(self, url: str) -> Optional[int]:
        """Extract post ID from URL using WordPress REST API"""
        # Try to get slug from URL
        slug = url.rstrip('/').split('/')[-1]

        try:
            response = requests.get(
                f"{self.api_base}/posts",
                params={'slug': slug},
                headers=self.get_auth_headers(),
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                if data and len(data) > 0:
                    return data[0]['id']
        except Exception as e:
            print(f"⚠️  Warning: Could not fetch post ID from URL: {e}")

        return None

    def update_post_meta(
        self,
        post_id: int,
        meta_description: Optional[str] = None,
        meta_title: Optional[str] = None,
        focus_keyword: Optional[str] = None
    ) -> bool:
        """Update Yoast meta for a single post"""
        data = {}

        if meta_description:
            data['yoast_meta_description'] = meta_description
        if meta_title:
            data['yoast_meta_title'] = meta_title
        if focus_keyword:
            data['yoast_focus_keyword'] = focus_keyword

        if not data:
            print("⚠️  No meta fields to update")
            return False

        try:
            url = f"{self.api_base}/posts/{post_id}"
            response = requests.post(
                url,
                headers=self.get_auth_headers(),
                json=data,
                timeout=30
            )

            if response.status_code in [200, 201]:
                print(f"✓ Updated post {post_id}")
                if meta_description:
                    print(f"  Meta description: {meta_description[:80]}...")
                if meta_title:
                    print(f"  Meta title: {meta_title}")
                return True
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return False

        except Exception as e:
            print(f"✗ Error updating post {post_id}: {e}")
            return False

    def batch_update_meta(self, updates: List[Dict]) -> Dict:
        """Batch update multiple posts using custom endpoint"""
        try:
            url = f"{self.custom_api}/update-yoast-meta"
            response = requests.post(
                url,
                headers=self.get_auth_headers(),
                json={'updates': updates},
                timeout=60
            )

            if response.status_code == 200:
                return response.json()
            else:
                print(f"✗ Batch API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error with batch update: {e}")
            return None

    def get_current_meta(self, post_id: int) -> Optional[Dict]:
        """Get current Yoast meta for a post"""
        try:
            url = f"{self.api_base}/posts/{post_id}"
            response = requests.get(
                url,
                headers=self.get_auth_headers(),
                timeout=10
            )

            if response.status_code == 200:
                data = response.json()
                return {
                    'title': data.get('title', {}).get('rendered', ''),
                    'meta_description': data.get('yoast_meta_description', ''),
                    'meta_title': data.get('yoast_meta_title', ''),
                    'focus_keyword': data.get('yoast_focus_keyword', ''),
                }
        except Exception as e:
            print(f"⚠️  Warning: Could not fetch current meta: {e}")

        return None


def main():
    parser = argparse.ArgumentParser(
        description='Update Yoast SEO meta descriptions via WordPress REST API'
    )
    parser.add_argument('--post-id', type=int, help='WordPress post ID')
    parser.add_argument('--url', help='Post URL (will lookup post ID)')
    parser.add_argument('--meta-description', help='New meta description')
    parser.add_argument('--meta-title', help='New meta title')
    parser.add_argument('--focus-keyword', help='Focus keyword')
    parser.add_argument('--from-json', help='JSON file with updates')
    parser.add_argument('--batch-update', help='JSON file for batch updates')
    parser.add_argument('--show-current', action='store_true',
                        help='Show current meta for post')

    args = parser.parse_args()

    # Get WordPress credentials
    try:
        site_url, username, password = get_wordpress_credentials()
    except Exception as e:
        print(f"✗ Error loading WordPress credentials: {e}")
        print("\nMake sure your .env file contains:")
        print("  WORDPRESS_SITE_URL=https://yourblog.com")
        print("  WORDPRESS_USERNAME=your_username")
        print("  WORDPRESS_APP_PASSWORD=your_app_password")
        sys.exit(1)

    updater = YoastMetaUpdater(site_url, username, password)

    # Handle different modes
    if args.batch_update:
        # Batch update via custom endpoint
        with open(args.batch_update, 'r') as f:
            updates = json.load(f)

        # Resolve URLs to post IDs
        for update in updates:
            if 'url' in update and 'post_id' not in update:
                post_id = updater.get_post_id_from_url(update['url'])
                if post_id:
                    update['post_id'] = post_id
                else:
                    print(f"⚠️  Could not resolve URL: {update['url']}")

        print(f"\nBatch updating {len(updates)} posts...")
        result = updater.batch_update_meta(updates)

        if result and result.get('success'):
            print(f"\n✓ Batch update completed!")
            for item in result.get('results', []):
                if item.get('success'):
                    print(f"  ✓ Post {item['post_id']}: {', '.join(item['updated_fields'])}")
                else:
                    print(f"  ✗ Post {item['post_id']}: {item.get('message', 'Failed')}")

    elif args.from_json:
        # Update from JSON file (sequential updates)
        with open(args.from_json, 'r') as f:
            updates = json.load(f)

        success_count = 0
        for update in updates:
            post_id = update.get('post_id')
            if not post_id and update.get('url'):
                post_id = updater.get_post_id_from_url(update['url'])

            if post_id:
                if updater.update_post_meta(
                    post_id,
                    update.get('meta_description'),
                    update.get('meta_title'),
                    update.get('focus_keyword')
                ):
                    success_count += 1

        print(f"\n✓ Updated {success_count}/{len(updates)} posts")

    elif args.post_id or args.url:
        # Single post update
        post_id = args.post_id
        if args.url and not post_id:
            post_id = updater.get_post_id_from_url(args.url)

        if not post_id:
            print("✗ Could not determine post ID")
            sys.exit(1)

        if args.show_current:
            current = updater.get_current_meta(post_id)
            if current:
                print(f"\nCurrent meta for post {post_id}:")
                print(f"  Title: {current['title']}")
                print(f"  Meta Title: {current['meta_title'] or '(not set)'}")
                print(f"  Meta Description: {current['meta_description'] or '(not set)'}")
                print(f"  Focus Keyword: {current['focus_keyword'] or '(not set)'}")
        else:
            updater.update_post_meta(
                post_id,
                args.meta_description,
                args.meta_title,
                args.focus_keyword
            )
    else:
        parser.print_help()
        sys.exit(1)


if __name__ == '__main__':
    main()
