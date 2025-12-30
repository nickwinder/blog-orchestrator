#!/usr/bin/env python3
"""
Publish blog posts to WordPress.com via REST API
"""

import json
import sys
import os
import requests
from datetime import datetime
from pathlib import Path
from typing import Optional

# Import centralized environment loader
from env_loader import get_wordpress_credentials

class WordPressPublisher:
    def __init__(self, site_url: str, username: str, password: str):
        self.site_url = site_url.rstrip('/')
        self.username = username
        self.password = password
        self.api_base = f"{self.site_url}/wp-json/wp/v2"

    def get_auth_headers(self) -> dict:
        """Get authentication headers"""
        import base64
        credentials = base64.b64encode(f"{self.username}:{self.password}".encode()).decode()
        return {
            "Authorization": f"Basic {credentials}",
            "Content-Type": "application/json"
        }

    def get_category_id(self, category_slug: str) -> Optional[int]:
        """Get category ID from slug"""
        if not category_slug:
            return None

        url = f"{self.api_base}/categories?slug={category_slug}"
        try:
            response = requests.get(url, headers=self.get_auth_headers())
            if response.status_code == 200:
                data = response.json()
                if data:
                    return data[0]['id']
        except Exception as e:
            print(f"⚠️ Warning: Could not fetch category: {e}")

        return None

    def upload_featured_image(self, image_path: str) -> Optional[int]:
        """Upload featured image and return media ID"""
        if not Path(image_path).exists():
            print(f"⚠️ Warning: Featured image not found: {image_path}")
            return None

        try:
            with open(image_path, 'rb') as f:
                files = {'file': f}
                url = f"{self.api_base}/media"
                response = requests.post(url, headers=self.get_auth_headers(), files=files)

                if response.status_code in [200, 201]:
                    return response.json()['id']
        except Exception as e:
            print(f"⚠️ Warning: Could not upload featured image: {e}")

        return None

    def create_post(self, post_data: dict, featured_image_path: Optional[str] = None) -> Optional[dict]:
        """Create a new post"""
        data = {
            "title": post_data.get('title'),
            "content": post_data.get('content'),
            "excerpt": post_data.get('excerpt'),
            "status": post_data.get('status', 'draft'),
            "format": post_data.get('format', 'standard')
        }

        # Add category
        if 'categories' in post_data and post_data['categories']:
            # Handle both slug strings and numeric IDs
            category_value = post_data['categories'][0]
            if isinstance(category_value, int):
                # Already a category ID from converter
                data['categories'] = post_data['categories']
                print(f"  ✓ Using category from converter (ID: {category_value})")
            else:
                # Category slug - look up ID
                cat_id = self.get_category_id(category_value)
                if cat_id:
                    data['categories'] = [cat_id]
                    print(f"  ✓ Mapped category '{category_value}' to ID: {cat_id}")
                else:
                    print(f"  ⚠️  Warning: Could not find category: {category_value}")

        # Add tags
        if 'tags' in post_data:
            data['tags'] = post_data['tags']

        # Handle featured image
        # First check if featured_media ID is already in post_data (from converter)
        if 'featured_media' in post_data and post_data['featured_media']:
            data['featured_media'] = post_data['featured_media']
            print(f"  ✓ Using featured image from converter (ID: {post_data['featured_media']})")
        # Otherwise, upload featured image if file path provided
        elif featured_image_path:
            media_id = self.upload_featured_image(featured_image_path)
            if media_id:
                data['featured_media'] = media_id
                print(f"  ✓ Uploaded featured image (ID: {media_id})")

        # Schedule post if date provided
        if post_data.get('scheduled_date'):
            data['date'] = post_data['scheduled_date']
            if data['status'] == 'draft':
                data['status'] = 'publish'  # WordPress requires publish status for scheduling

        try:
            url = f"{self.api_base}/posts"
            response = requests.post(
                url,
                headers=self.get_auth_headers(),
                json=data,
                timeout=30
            )

            if response.status_code in [200, 201]:
                return response.json()
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error creating post: {e}")
            return None

    def update_post(self, post_id: int, post_data: dict) -> Optional[dict]:
        """Update existing post"""
        data = {
            "title": post_data.get('title'),
            "content": post_data.get('content'),
            "excerpt": post_data.get('excerpt'),
            "status": post_data.get('status', 'draft')
        }

        try:
            url = f"{self.api_base}/posts/{post_id}"
            response = requests.post(
                url,
                headers=self.get_auth_headers(),
                json=data,
                timeout=30
            )

            if response.status_code in [200, 201]:
                return response.json()
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error updating post: {e}")
            return None

def main():
    if len(sys.argv) < 2:
        print("Usage: python publish_to_wordpress.py <post-draft.json> [--status draft|publish] [--schedule YYYY-MM-DD] [--update POST_ID]")
        sys.exit(1)

    json_file = sys.argv[1]
    status = 'draft'
    scheduled_date = None
    post_id_to_update = None
    featured_image_path = None

    # Parse arguments
    i = 2
    while i < len(sys.argv):
        arg = sys.argv[i]
        if arg == '--status' and i + 1 < len(sys.argv):
            status = sys.argv[i + 1]
            i += 2
        elif arg == '--schedule' and i + 1 < len(sys.argv):
            scheduled_date = sys.argv[i + 1]
            i += 2
        elif arg == '--update' and i + 1 < len(sys.argv):
            post_id_to_update = int(sys.argv[i + 1])
            i += 2
        elif arg == '--featured-image' and i + 1 < len(sys.argv):
            featured_image_path = sys.argv[i + 1]
            i += 2
        else:
            i += 1

    # Load post data
    try:
        with open(json_file, 'r', encoding='utf-8') as f:
            post_data = json.load(f)
    except Exception as e:
        print(f"✗ Error loading JSON: {e}")
        sys.exit(1)

    # Get WordPress credentials (automatically loads .env and validates)
    site_url, username, password = get_wordpress_credentials()

    # Initialize publisher
    publisher = WordPressPublisher(site_url, username, password)

    # Add status and scheduled date
    post_data['status'] = status
    if scheduled_date:
        post_data['scheduled_date'] = f"{scheduled_date}T08:00:00"

    print(f"\n{'='*60}")
    print("📝 WORDPRESS PUBLISHING")
    print(f"{'='*60}\n")

    # Publish or update
    if post_id_to_update:
        print(f"Updating post #{post_id_to_update}...")
        result = publisher.update_post(post_id_to_update, post_data)
    else:
        print(f"Publishing new post...")
        result = publisher.create_post(post_data, featured_image_path)

    if result:
        print(f"✓ Success!")
        print(f"  Title: {result.get('title', {}).get('rendered', 'N/A')}")
        print(f"  Post ID: {result.get('id')}")
        print(f"  Status: {result.get('status')}")
        if 'date_gmt' in result:
            print(f"  Published: {result.get('date_gmt')}")
        if 'link' in result:
            print(f"  URL: {result.get('link')}")
        print(f"\n{'='*60}\n")
    else:
        print(f"✗ Publishing failed")
        sys.exit(1)

if __name__ == "__main__":
    main()
