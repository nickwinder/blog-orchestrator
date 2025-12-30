#!/usr/bin/env python3
"""
Fetch Reusable Blocks from WordPress

Fetches all reusable blocks from your WordPress site and saves them to the
wordpress-reusable-blocks.json reference file.

This should be run whenever you add or update reusable blocks in WordPress
to keep your local reference in sync.

Usage:
    python3 fetch_reusable_blocks.py
"""

import json
import requests
import sys
from datetime import datetime
from pathlib import Path

# Import centralized environment loader
from env_loader import get_wordpress_credentials


def fetch_reusable_blocks():
    """Fetch reusable blocks from WordPress REST API and save to reference file"""

    # Get WordPress credentials
    try:
        site_url, username, password = get_wordpress_credentials()
    except Exception as e:
        print(f"❌ Error loading WordPress credentials: {e}")
        sys.exit(1)

    site_url = site_url.rstrip('/')
    api_url = f"{site_url}/wp-json/wp/v2/blocks"

    print(f"📡 Fetching reusable blocks from: {api_url}")

    try:
        response = requests.get(
            api_url,
            auth=(username, password),
            params={'per_page': 100},
            timeout=30
        )

        if response.status_code == 200:
            blocks = response.json()
            print(f"✅ Fetched {len(blocks)} reusable block(s)")

            # Build the reference data structure
            reusable_blocks = {}
            for block in blocks:
                block_id = block.get('id')
                title = block.get('title', {}).get('rendered', 'Untitled')
                slug = block.get('slug', '')

                if slug:
                    reusable_blocks[slug] = {
                        'id': block_id,
                        'title': title,
                        'slug': slug
                    }
                    print(f"  ✓ {title} (slug: {slug}, id: {block_id})")

            # Create the output structure
            output_data = {
                'description': 'WordPress reusable blocks slug → ID mapping. Use these block slugs in block-template-config.json with block_type=\'wp:block\' to reference saved reusable blocks.',
                'endpoint': '/wp-json/wp/v2/blocks',
                'reference_format': '<!-- wp:block {"ref":ID} /-->',
                'site_url': site_url,
                'last_fetched': datetime.now().isoformat(),
                'total_blocks': len(reusable_blocks),
                'reusable_blocks': reusable_blocks
            }

            # Save to reference file
            output_path = Path(__file__).parent.parent / 'references' / 'wordpress-reusable-blocks.json'
            output_path.parent.mkdir(parents=True, exist_ok=True)

            with open(output_path, 'w', encoding='utf-8') as f:
                json.dump(output_data, f, indent=2, ensure_ascii=False)

            print(f"\n✅ Saved reusable blocks to: {output_path}")
            print(f"   Total blocks: {len(reusable_blocks)}")

        elif response.status_code == 401:
            print(f"❌ Authentication failed (HTTP 401)")
            print(f"   Please check your WordPress credentials in .env")
            sys.exit(1)
        else:
            print(f"❌ Error fetching blocks (HTTP {response.status_code})")
            print(f"   Response: {response.text}")
            sys.exit(1)

    except requests.exceptions.Timeout:
        print(f"❌ Request timed out")
        print(f"   Your WordPress site may be slow or unreachable")
        sys.exit(1)
    except requests.exceptions.ConnectionError:
        print(f"❌ Connection error")
        print(f"   Please check your WORDPRESS_SITE_URL in .env")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Unexpected error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    fetch_reusable_blocks()
