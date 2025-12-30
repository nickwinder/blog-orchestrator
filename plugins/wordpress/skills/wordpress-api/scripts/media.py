#!/usr/bin/env python3
"""
Fetch WordPress reusable blocks (wp_block post type) and create ID → slug mapping.
This mapping is used by convert_to_wordpress.py to resolve block IDs for referencing.

Endpoint: /wp-json/wp/v2/blocks
Returns: Editor Blocks (saved/synced reusable blocks)
Reference format: <!-- wp:block {"ref":ID} /-->
"""

import json
import sys
import requests
import os
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

# Import centralized environment loader
from env_loader import get_wordpress_credentials

class ReusableBlocksFetcher:
    """Fetch and manage WordPress reusable blocks"""

    def __init__(self, site_url: str, username: str, password: str):
        """Initialize fetcher with WordPress credentials"""
        self.site_url = site_url.rstrip('/')
        self.username = username
        self.password = password
        self.auth = (username, password)
        self.blocks = {}

    def fetch_blocks(self) -> Optional[Dict[str, Any]]:
        """
        Fetch all reusable blocks from WordPress REST API (/wp/v2/blocks)

        Returns:
            Dictionary mapping slug → block info, or None if fetch failed
        """
        url = f"{self.site_url}/wp-json/wp/v2/blocks"

        print(f"📡 Fetching reusable blocks from: {url}")

        try:
            response = requests.get(url, auth=self.auth, timeout=10)

            if response.status_code == 200:
                blocks_list = response.json()
                print(f"✅ Found {len(blocks_list)} reusable block(s)\n")

                # Convert list to slug → info mapping
                for block in blocks_list:
                    block_id = block.get('id')
                    title = block.get('title', {})
                    if isinstance(title, dict):
                        title = title.get('rendered', 'Untitled')
                    slug = block.get('slug', '')

                    if block_id and slug:
                        self.blocks[slug] = {
                            'id': block_id,
                            'title': title,
                            'slug': slug,
                        }
                        print(f"  ✓ {slug:40} (ID: {block_id:5}) - {title}")

                return self.blocks

            elif response.status_code == 401:
                print("❌ FATAL ERROR: Unauthorized (401)")
                print("The REST API returned permission denied.")
                print("Verify WORDPRESS_USERNAME and WORDPRESS_APP_PASSWORD in .env are correct.")
                sys.exit(1)

            elif response.status_code == 403:
                print("❌ FATAL ERROR: Forbidden (403)")
                print("Your user account does not have permission to access blocks.")
                print("Ensure you're using an admin account's credentials.")
                sys.exit(1)

            else:
                print(f"❌ FATAL ERROR: REST API returned status {response.status_code}")
                print(f"Response: {response.text[:200]}")
                sys.exit(1)

        except requests.exceptions.ConnectionError:
            print(f"❌ FATAL ERROR: Cannot connect to {self.site_url}")
            print("Verify WORDPRESS_SITE_URL is correct and the site is online.")
            sys.exit(1)

        except requests.exceptions.Timeout:
            print(f"❌ FATAL ERROR: REST API request timed out")
            print("The WordPress site is not responding in time.")
            sys.exit(1)

        except Exception as e:
            print(f"❌ FATAL ERROR: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

    def _get_mapping_path(self) -> Path:
        """Get the mapping file path"""
        script_dir = Path(__file__).parent
        return script_dir.parent / 'references' / 'wordpress-reusable-blocks.json'

    def save_mapping(self, output_file: Path) -> bool:
        """
        Save slug → ID mapping to JSON file

        Args:
            output_file: Path to output JSON file

        Returns:
            True if successful, False otherwise
        """

        mapping_data = {
            "description": "WordPress reusable blocks slug → ID mapping. Use these block slugs in block-template-config.json with block_type='wp:block' to reference saved reusable blocks.",
            "endpoint": "/wp-json/wp/v2/blocks",
            "reference_format": "<!-- wp:block {\"ref\":ID} /-->",
            "site_url": self.site_url,
            "last_fetched": datetime.now().isoformat(),
            "total_blocks": len(self.blocks),
            "reusable_blocks": self.blocks
        }

        try:
            output_file.parent.mkdir(parents=True, exist_ok=True)

            with open(output_file, 'w') as f:
                json.dump(mapping_data, f, indent=2)

            print(f"✅ Saved {len(self.blocks)} reusable blocks to: {output_file}\n")
            return True

        except Exception as e:
            print(f"❌ FATAL ERROR: Could not save mapping file: {e}")
            sys.exit(1)

def main():
    """Fetch reusable blocks and save mapping"""

    # Get WordPress credentials (automatically loads .env and validates)
    site_url, username, password = get_wordpress_credentials()

    site_url = site_url.rstrip('/')

    # Determine output file path
    script_dir = Path(__file__).parent
    output_file = script_dir.parent / 'references' / 'wordpress-reusable-blocks.json'

    # Fetch blocks
    fetcher = ReusableBlocksFetcher(site_url, username, password)
    blocks = fetcher.fetch_blocks()

    if blocks is None:
        print("❌ FATAL ERROR: Failed to fetch blocks from WordPress REST API")
        sys.exit(1)

    # Save mapping
    if not fetcher.save_mapping(output_file):
        print("❌ FATAL ERROR: Failed to save mapping file")
        sys.exit(1)

    # If no blocks found, that's still a success but warn the user
    if not blocks:
        print("⚠️  WARNING: No reusable blocks found on WordPress site")
        print("   Create reusable blocks in WordPress and run this script again")
        print(f"   Mapping file created at: {output_file}")
        return

    print("📋 Slug → ID Mapping (for block_template-config.json):")
    for slug, info in sorted(fetcher.blocks.items()):
        print(f"  {slug:40} → ID {info['id']:5} ({info['title']})")

    print("\n✅ Reusable blocks mapping created successfully!")
    print(f"   Use these block slugs in block-template-config.json")
    print(f"   Example configuration:")
    print(f'     {{"name": "my-block", "block_type": "wp:block", "block_slug": "custom-block-slug", "insert_position": "after_first_heading"}}')

if __name__ == "__main__":
    main()
