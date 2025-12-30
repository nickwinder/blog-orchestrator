#!/usr/bin/env python3
"""
WordPress Placeholder Converter

Converts markdown files with block placeholders to WordPress blocks.
This is the mechanical conversion stage after intelligent content preparation.

Uses convention-based parameter mapping: blocks with data-param attributes
are automatically handled without code changes. Complex blocks use specialized handlers.

Usage:
    python3 convert_from_placeholders.py INPUT_FILE [--output OUTPUT_FILE]

Example:
    python3 convert_from_placeholders.py content/wordpress-ready/blog-post.md \
        --output post-draft.json
"""

import os
import sys
import re
import json
import yaml
import argparse
import requests
import hashlib
import uuid
from urllib.parse import quote
from pathlib import Path
from typing import Dict, List, Optional, Tuple

# Import centralized environment loader
from env_loader import get_wordpress_credentials, load_env


class PlaceholderConverter:
    """Convert markdown with placeholders to WordPress blocks using convention-based mapping"""

    def __init__(self, post_url: Optional[str] = None):
        """Initialize converter"""
        self.reusable_blocks_mapping = {}
        self.wordpress_images = []  # WordPress images metadata
        self.post_url = post_url  # Blog post URL for reference

        # Load WordPress data
        self.load_wordpress_data()
        self.load_wordpress_images_metadata()

    def load_wordpress_data(self):
        """Load reusable blocks from WordPress"""
        # Get WordPress credentials (automatically loads .env and validates)
        site_url, username, password = get_wordpress_credentials()

        # Load reusable blocks
        self.load_reusable_blocks(site_url, username, password)

    def load_reusable_blocks(self, site_url: str, username: str, password: str):
        """Fetch reusable blocks from WordPress REST API"""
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
                print(f"✓ Fetched {len(blocks)} reusable block(s)")

                # Parse blocks and store by slug
                for block in blocks:
                    block_id = block.get('id')
                    title = block.get('title', {}).get('rendered', '')
                    slug = block.get('slug', '')
                    content = block.get('content', {}).get('raw', '')

                    self.reusable_blocks_mapping[slug] = {
                        'id': block_id,
                        'title': title,
                        'content': content
                    }

                    print(f"  ✓ {title} ({slug})")

            else:
                print(f"❌ Error fetching blocks (HTTP {response.status_code}): {response.text}")
                sys.exit(1)

        except Exception as e:
            print(f"❌ Error loading WordPress blocks: {e}")
            sys.exit(1)

    def load_wordpress_images_metadata(self):
        """Load WordPress image metadata for ID lookups from local JSON file"""
        # Try to load from local JSON file first (much faster and complete)
        metadata_path = Path('content/website/images/wordpress-images-metadata-2025-12-27.json')

        if metadata_path.exists():
            try:
                with open(metadata_path, 'r') as f:
                    self.wordpress_images = json.load(f)
                    print(f"✓ Loaded {len(self.wordpress_images)} image metadata entries from local file")
                    return
            except Exception as e:
                print(f"⚠️  Warning: Could not load local metadata file: {e}")

        # Fallback to API if local file not available
        # Credentials should already be loaded by load_wordpress_data()
        # but we'll use os.getenv() since they're in the environment now
        site_url = os.getenv('WORDPRESS_SITE_URL')
        username = os.getenv('WORDPRESS_USERNAME')
        password = os.getenv('WORDPRESS_APP_PASSWORD')

        if not all([site_url, username, password]):
            print("⚠️  Warning: WordPress credentials not available for image metadata API fallback")
            return

        site_url = site_url.rstrip('/')
        api_url = f"{site_url}/wp-json/wp/v2/media"

        try:
            response = requests.get(
                api_url,
                auth=(username, password),
                params={'per_page': 100},
                timeout=30
            )

            if response.status_code == 200:
                self.wordpress_images = response.json()
                print(f"✓ Loaded {len(self.wordpress_images)} image metadata entries from API (limited to 100)")
        except Exception as e:
            print(f"⚠️  Warning: Could not load image metadata: {e}")

    def get_image_id_from_url(self, image_url: str) -> tuple[Optional[int], Optional[str]]:
        """
        Look up WordPress media ID and actual URL from image URL with intelligent fuzzy matching.

        Strategy:
        1. Try exact path match in local metadata first
        2. Extract key terms from filename (brand, model, variant) for fuzzy matching
        3. Find best matching image in WordPress media library (local metadata)
        4. Fall back to WordPress API query if not found in local metadata

        Returns:
            tuple: (image_id, actual_wordpress_url) or (None, None) if not found
        """
        # Extract just the path portion for comparison (everything after /wp-content/)
        if '/wp-content/' in image_url:
            search_path = '/wp-content/' + image_url.split('/wp-content/')[-1].split('?')[0]
        else:
            search_path = image_url

        # Try exact match first
        for image in self.wordpress_images:
            source_url = image.get('source_url', '')
            if source_url and search_path in source_url:
                return (image.get('id'), source_url)

        # If no exact match, try fuzzy matching for shoe images
        # Extract filename without extension
        filename = search_path.split('/')[-1]
        name_parts = filename.lower().replace('.jpg', '').replace('.png', '').replace('.jpeg', '')

        # Extract key terms (brand, model, variant)
        # Examples:
        #   example-product-name-variant -> [example, product, name]
        #   brand-shoes-model -> [brand, shoes, model]
        key_terms = [term for term in name_parts.split('-') if len(term) > 2]

        if len(key_terms) >= 2:  # Need at least 2 terms for meaningful matching
            # Find images that match most key terms
            # Prefer hero/style images over outline/detail shots
            best_match = None
            best_score = 0

            # Image type preferences (higher = better for product cards)
            type_preferences = {
                'hero': 10,      # Best - main product shot
                'style': 8,      # Good - shows shoe styling
                'overview': 5,   # Decent - general view
                'outline': -5,   # Avoid - just outline/silhouette
                'toes': -3,      # Avoid - detail shot
                'upper': -3,     # Avoid - detail shot
                'outsole': -3,   # Avoid - bottom view
                'durability': -3, # Avoid - wear/tear shot
                'usage': -2,     # Avoid - in-use shot
            }

            for image in self.wordpress_images:
                source_url = image.get('source_url', '').lower()

                # Count how many key terms appear in this image URL
                term_score = sum(1 for term in key_terms if term in source_url)

                # Apply image type preference bonus/penalty
                type_bonus = 0
                for img_type, bonus in type_preferences.items():
                    if img_type in source_url:
                        type_bonus = bonus
                        break

                # Final score = term matches + type preference
                total_score = term_score + (type_bonus * 0.1)  # Type bonus is 10% weight

                # Prefer images with more matching terms and better type
                if total_score > best_score:
                    best_score = total_score
                    best_match = image

            # STRICT VALIDATION: Only use fuzzy match if:
            # 1. We matched ALL key terms (not just 2+)
            # 2. OR the filename base matches exactly (before extensions/scaling)
            if best_match:
                matched_url = best_match.get('source_url', '').lower()
                matched_filename = matched_url.split('/')[-1].split('?')[0]

                # Count matching terms
                matching_terms = sum(1 for term in key_terms if term in matched_url)

                # Extract base name (before -scaled, extensions, etc)
                requested_base = filename.lower().rsplit('.', 1)[0].replace('-scaled', '')
                matched_base = matched_filename.rsplit('.', 1)[0].replace('-scaled', '')

                # Only accept if:
                # - ALL terms match AND bases are identical, OR
                # - Exact filename match (excluding scale/extension variations)
                is_valid_match = (
                    matching_terms == len(key_terms) and requested_base == matched_base
                ) or (
                    requested_base == matched_base
                )

                if is_valid_match:
                    matched_id = best_match.get('id')

                    # Show which type was selected
                    img_type = 'default'
                    for type_name in type_preferences.keys():
                        if type_name in matched_filename:
                            img_type = type_name
                            break

                    print(f"  ℹ️  Fuzzy matched image:")
                    print(f"     Requested: {filename}")
                    print(f"     Found: {matched_filename}")
                    print(f"     Type: {img_type}")
                    return (matched_id, best_match.get('source_url', ''))

        # Fallback: Query WordPress API directly for this specific image
        # This handles cases where local metadata is incomplete
        return self._fetch_image_id_from_api(image_url)

    def _fetch_image_id_from_api(self, image_url: str) -> tuple[Optional[int], Optional[str]]:
        """
        Fetch image ID from WordPress API by searching for the image URL.
        This is a fallback when local metadata doesn't contain the image.

        Args:
            image_url: The image URL to search for

        Returns:
            tuple: (image_id, actual_wordpress_url) or (None, None) if not found
        """
        site_url = os.getenv('WORDPRESS_SITE_URL')
        username = os.getenv('WORDPRESS_USERNAME')
        password = os.getenv('WORDPRESS_APP_PASSWORD')

        if not all([site_url, username, password]):
            return (None, None)

        # Extract filename from URL
        filename = image_url.split('/')[-1].split('?')[0]

        try:
            api_url = f"{site_url.rstrip('/')}/wp-json/wp/v2/media"

            # Search by filename
            response = requests.get(
                api_url,
                auth=(username, password),
                params={'search': filename, 'per_page': 10},
                timeout=10
            )

            if response.status_code == 200:
                media_items = response.json()

                # Find exact match by comparing source_url
                for item in media_items:
                    source_url = item.get('source_url', '')
                    if filename in source_url:
                        media_id = item.get('id')
                        print(f"  ℹ️  Found image via API: {filename} (ID: {media_id})")
                        return (media_id, source_url)

        except Exception as e:
            print(f"  ⚠️  API fallback failed: {e}")

        return (None, None)

    def normalize_image_url(self, url: str) -> str:
        """Normalize image URL (remove query parameters, etc.)"""
        return url.split('?')[0] if '?' in url else url

    def parse_placeholder(self, line: str) -> Optional[Tuple[str, Dict[str, str]]]:
        """
        Parse a block placeholder line

        Returns: (block_slug, parameters_dict) or None if not a placeholder
        """
        # Pattern: {{BLOCK:block-slug|param1="value1"|param2="value2"}}
        pattern = r'\{\{BLOCK:([^\|\}]+)(?:\|([^\}]+))?\}\}'
        match = re.search(pattern, line.strip())

        if not match:
            return None

        block_slug = match.group(1).strip()
        param_string = match.group(2)

        params = {}
        if param_string:
            # Parse key="value" pairs
            param_pattern = r'([^=\|]+)="([^"]*)"'
            for param_match in re.finditer(param_pattern, param_string):
                key = param_match.group(1).strip()
                value = param_match.group(2)
                params[key] = value

        return block_slug, params

    def _generate_unique_block_id(self) -> str:
        """
        Generate a unique 7-character ID for Stackable blocks.

        Stackable uses short hex-like IDs (e.g., "4706c45") for uniqueId, CSS classes,
        and data-block-id attributes. Each block instance needs a unique ID to prevent
        CSS conflicts when multiple instances of the same block appear on the same page.
        """
        return uuid.uuid4().hex[:7]

    def _replace_block_unique_id(self, content: str, old_id: str, new_id: str) -> str:
        """
        Replace all occurrences of a Stackable block's uniqueId with a new ID.

        This updates:
        - JSON attribute: "uniqueId":"OLD_ID"
        - CSS classes: .stk-OLD_ID
        - data-block-id attribute: data-block-id="OLD_ID"
        - HTML classes: stk-OLD_ID

        Args:
            content: Block HTML content
            old_id: Original uniqueId from template
            new_id: New unique ID to use

        Returns:
            Content with all ID references updated
        """
        # Replace JSON uniqueId
        content = re.sub(
            rf'"uniqueId":"{re.escape(old_id)}"',
            f'"uniqueId":"{new_id}"',
            content
        )

        # Replace CSS class selectors (.stk-XXXXXX)
        content = re.sub(
            rf'\.stk-{re.escape(old_id)}',
            f'.stk-{new_id}',
            content
        )

        # Replace data-block-id attribute
        content = re.sub(
            rf'data-block-id="{re.escape(old_id)}"',
            f'data-block-id="{new_id}"',
            content
        )

        # Replace HTML class references (stk-XXXXXX in class attribute)
        content = re.sub(
            rf'(\bstk-){re.escape(old_id)}(\b)',
            rf'\g<1>{new_id}\g<2>',
            content
        )

        return content

    def expand_reusable_block(self, block_slug: str, params: Dict[str, str]) -> str:
        """
        Expand a reusable block with dynamic parameters using convention-based mapping.

        Three-stage approach:
        1. Generate unique ID: Replace template's uniqueId with a fresh ID to prevent CSS conflicts
        2. Convention-based: Auto-inject parameters into elements with data-param attributes
        3. Specialized: Apply block-specific handlers for complex parameters (images, media IDs, etc.)

        Args:
            block_slug: The slug of the reusable block
            params: Dictionary of parameters to inject

        Returns:
            Expanded block HTML
        """
        # Check if block exists
        if block_slug not in self.reusable_blocks_mapping:
            raise ValueError(f"❌ Block '{block_slug}' not found in loaded blocks")

        block_info = self.reusable_blocks_mapping[block_slug]
        content = block_info.get('content', '')

        if not content:
            raise ValueError(f"❌ Block '{block_slug}' has no content")

        expanded_content = content

        # Stage 0: Generate unique block ID to prevent CSS conflicts
        # Extract the original uniqueId from the template
        uid_match = re.search(r'"uniqueId":"([^"]+)"', content)
        if uid_match:
            old_id = uid_match.group(1)
            new_id = self._generate_unique_block_id()
            expanded_content = self._replace_block_unique_id(expanded_content, old_id, new_id)
            # Also replace any nested block IDs (like the heading inside diagonal-header)
            # Find all uniqueIds in the content and replace them
            for nested_match in re.finditer(r'"uniqueId":"([^"]+)"', content):
                nested_old_id = nested_match.group(1)
                if nested_old_id != old_id:  # Don't re-process the main ID
                    nested_new_id = self._generate_unique_block_id()
                    expanded_content = self._replace_block_unique_id(expanded_content, nested_old_id, nested_new_id)

        # Stage 1: Convention-based parameter injection (handles 90% of cases)
        expanded_content = self._inject_data_param_attributes(expanded_content, params)

        # Stage 2: Specialized parameter handlers for complex blocks
        expanded_content = self._apply_specialized_handlers(block_slug, expanded_content, params)

        return expanded_content

    def _inject_data_param_attributes(self, content: str, params: Dict[str, str]) -> str:
        """
        Stage 1: Convention-based parameter injection.

        Automatically inject parameters into elements with data-param attributes.
        This enables new blocks to work without code changes - just add data-param
        attributes to your WordPress reusable block and parameters are injected.

        Patterns handled:
        - <element data-param="name">text</element> → replaces text content
        - <element data-param="name" src="..."> → replaces src/href/value attributes

        Examples:
        - <h4 data-param="heading">Old</h4> with heading="New" → <h4>New</h4>
        - <img data-param="image" src="old.jpg" /> with image="new.jpg" → <img src="new.jpg" />

        Args:
            content: Block HTML content
            params: Dictionary of parameters to inject

        Returns:
            Content with convention-based parameters injected
        """
        for param_name, param_value in params.items():
            # Pattern 1: Replace text content in elements with data-param="name"
            # Matches: <tag data-param="name" ...>OLD_CONTENT</tag>
            # Replaces with: <tag data-param="name" ...>NEW_CONTENT</tag>
            content = re.sub(
                rf'(<[^>]*data-param="{re.escape(param_name)}"[^>]*>)[^<]*(</)',
                lambda m: f'{m.group(1)}{param_value}{m.group(2)}',
                content,
                flags=re.DOTALL
            )

            # Pattern 2: Replace attribute values in elements with data-param="name"
            # Handles src="", href="", value="", alt="", title="", etc.
            # Matches: <tag data-param="name" ... attr="OLD_VALUE" ...>
            # Replaces with: <tag data-param="name" ... attr="NEW_VALUE" ...>
            content = re.sub(
                rf'(<[^>]*data-param="{re.escape(param_name)}"[^>]*\s)(src|href|value|alt|title|data-url)="[^"]*"',
                lambda m: f'{m.group(1)}{m.group(2)}="{param_value}"',
                content
            )

        return content

    def _apply_specialized_handlers(self, block_slug: str, content: str, params: Dict[str, str]) -> str:
        """
        Stage 2: Apply specialized handlers for complex parameters.

        Some parameters require more sophisticated handling:
        - Images (WordPress media IDs, dimensions, multiple attributes)
        - Backgrounds (CSS, JSON attributes, media IDs)
        - Structured data (shoe cards, product specifications)

        Args:
            block_slug: Block type identifier
            content: Block content (already processed by convention handler)
            params: Parameter dictionary

        Returns:
            Content with specialized parameters applied
        """
        # Image handling: normalize URLs, lookup media IDs, update multiple attributes
        if any(key in params for key in ['url', 'alt', 'image_url']) or 'image' in block_slug.lower():
            content = self._handle_image_parameters(content, params)

        # Background handling: media IDs, CSS, JSON attributes
        if 'background' in params or 'blockBackgroundMediaUrl' in content:
            content = self._handle_background_parameters(content, params)

        # Shoe card handling: structured specifications and links
        if 'shoe-card' in block_slug or any(key in params for key in ['name', 'stack', 'weight', 'brand']):
            content = self._handle_shoe_card_parameters(content, params)

        # Diagonal header handling: heading text replacement
        if 'diagonal-header' in block_slug and 'heading' in params:
            content = self._handle_diagonal_header_parameters(content, params)

        # Small price card handling: website, shoe name, and buy button URL
        if 'small-price-card' in block_slug or any(key in params for key in ['website', 'shoe_name', 'buy_url']):
            content = self._handle_small_price_card_parameters(content, params)

        # Intro shoe card handling: specs, pros/cons, images, buttons
        if 'intro-shoe-card' in block_slug or any(key in params for key in ['made_for', 'pros', 'cons', 'image1']):
            content = self._handle_intro_shoe_card_parameters(content, params)

        return content

    def _handle_image_parameters(self, content: str, params: Dict[str, str]) -> str:
        """
        Handle image-specific complexity:
        - URL normalization
        - WordPress media ID lookup
        - JSON imageUrl and imageId attributes
        - HTML src and wp-image-XXXX class
        - Alt text positioning
        """
        # Inject image URL
        if 'url' in params:
            image_url = self.normalize_image_url(params['url'])

            # Update JSON attribute (imageUrl)
            content = re.sub(
                r'"imageUrl":"[^"]*"',
                rf'"imageUrl":"{image_url}"',
                content
            )

            # Update HTML src attribute
            content = re.sub(
                r'(<img[^>]*\s)src="[^"]*"',
                rf'\1src="{image_url}"',
                content
            )

            # Get the WordPress media library ID for this image
            image_id, actual_url = self.get_image_id_from_url(image_url)

            # Validate image exists
            if not image_id and not actual_url:
                filename = image_url.split('/')[-1]
                print(f"  ✗ ERROR: Image not found in WordPress media library")
                print(f"     Requested: {filename}")
                print(f"     This image must be uploaded to WordPress before publishing")

            # 2. Replace JSON imageId attribute (if we found the ID)
            if image_id:
                content = re.sub(
                    r'"imageId":\d+',
                    rf'"imageId":{image_id}',
                    content,
                    count=1
                )

                # Replace HTML wp-image-XXXX class
                content = re.sub(
                    r'(class="[^"]*\b)wp-image-\d+(\b[^"]*")',
                    rf'\1wp-image-{image_id}\2',
                    content,
                    count=1
                )

        # Inject alt text
        if 'alt' in params:
            alt_text = params['alt']

            # Remove existing alt attributes
            content = re.sub(r'\s+alt="[^"]*"', '', content)

            # Add alt at end before closing tag (self-closing aware)
            if re.search(r'<img[^>]*/>', content):
                content = re.sub(
                    r'(<img[^>]*)\s*/>',
                    rf'\1 alt="{alt_text}"/>',
                    content
                )
            else:
                content = re.sub(
                    r'(<img[^>]*)>',
                    rf'\1 alt="{alt_text}">',
                    content
                )

        return content

    def _handle_background_parameters(self, content: str, params: Dict[str, str]) -> str:
        """
        Handle background image complexity:
        - Media ID lookup
        - JSON blockBackgroundMediaId and blockBackgroundMediaUrl
        - CSS background-image:url()
        - Fallback handling for missing media IDs
        """
        if 'background' not in params:
            # Handle default background images without parameter
            has_url = '"blockBackgroundMediaUrl":"' in content
            has_id = '"blockBackgroundMediaId":' in content

            if has_url and not has_id:
                # Extract the background URL from the block
                url_match = re.search(r'"blockBackgroundMediaUrl":"([^"]+)"', content)
                if url_match:
                    background_url = url_match.group(1)
                    media_id, actual_url = self.get_image_id_from_url(background_url)

                    if media_id:
                        # Add blockBackgroundMediaId before blockBackgroundMediaUrl
                        content = re.sub(
                            r'("blockBackgroundMediaUrl":"[^"]*")',
                            rf'"blockBackgroundMediaId":{media_id},\1',
                            content
                        )
                        print(f"  → Set background media ID for template default: {media_id}")
                    else:
                        # Can't find media ID - keep background URL anyway
                        # WordPress can display images without media IDs, they just won't be tracked in media library
                        print(f"  ⚠️  Warning: Could not find media ID for background image")
                        print(f"     URL: {background_url}")
                        print(f"     The background will display but won't be tracked in WordPress media library")
                        # Note: We're keeping the blockBackgroundMediaUrl and CSS background-image
                        # so the image still displays correctly
            return content

        background_url = self.normalize_image_url(params['background'])

        # Look up the WordPress media ID for this image
        media_id, actual_url = self.get_image_id_from_url(background_url)

        if not media_id and not actual_url:
            # Image doesn't exist - report error
            filename = background_url.split('/')[-1]
            print(f"  ✗ ERROR: Background image not found in WordPress media library")
            print(f"     Requested: {filename}")
            print(f"     This image must be uploaded to WordPress before publishing")
        elif media_id:
            # Update JSON attribute (blockBackgroundMediaId)
            if '"blockBackgroundMediaId":' in content:
                content = re.sub(
                    r'"blockBackgroundMediaId":\d+',
                    rf'"blockBackgroundMediaId":{media_id}',
                    content
                )
            else:
                content = re.sub(
                    r'("blockBackgroundMediaUrl":"[^"]*")',
                    rf'"blockBackgroundMediaId":{media_id},\1',
                    content
                )
            print(f"  → Set background media ID: {media_id}")

        # Update JSON attribute (blockBackgroundMediaUrl)
        content = re.sub(
            r'"blockBackgroundMediaUrl":"[^"]*"',
            rf'"blockBackgroundMediaUrl":"{background_url}"',
            content
        )

        # Update CSS background-image
        content = re.sub(
            r'background-image:url\([^)]+\)',
            rf'background-image:url({background_url})',
            content
        )

        return content

    def _handle_shoe_card_parameters(self, content: str, params: Dict[str, str]) -> str:
        """
        Handle shoe card structured data:
        - Product specifications (stack, weight, type, width)
        - Image with media ID lookup
        - Review link in multiple locations
        - Description text with link preservation
        """
        # Shoe name - replace heading text (h4, h3, or h2)
        if 'name' in params:
            shoe_name = params['name']
            content = re.sub(
                r'(<h[2-6][^>]*>)[^<]+(</h[2-6]>)',
                rf'\1{shoe_name}\2',
                content,
                count=1
            )

        # Stack height - replace text like "Stack height: 25mm"
        if 'stack' in params:
            stack_value = params['stack']
            content = re.sub(
                r'(<strong>(?:<span[^>]*>)?[^<]*Stack height[^<]*(?:</span>)?</strong>):\s*[^<]+',
                rf'\1: {stack_value}',
                content,
                flags=re.IGNORECASE
            )

        # Weight - replace text like "Weight: 11oz / 314g"
        if 'weight' in params:
            weight_value = params['weight']
            content = re.sub(
                r'(<strong>(?:<span[^>]*>)?[^<]*Weight[^<]*(?:</span>)?</strong>):\s*[^<]+',
                rf'\1: {weight_value}',
                content,
                flags=re.IGNORECASE
            )

        # Type - replace text like "Type: Trail"
        if 'type' in params:
            type_value = params['type']
            content = re.sub(
                r'(<strong>(?:<span[^>]*>)?[^<]*Type[^<]*(?:</span>)?</strong>):\s*[^<]+',
                rf'\1: {type_value}',
                content,
                flags=re.IGNORECASE
            )

        # Width - replace text like "Width: Wide"
        if 'width' in params:
            width_value = params['width']
            content = re.sub(
                r'(<strong>(?:<span[^>]*>)?[^<]*Width[^<]*(?:</span>)?</strong>):\s*[^<]+',
                rf'\1: {width_value}',
                content,
                flags=re.IGNORECASE
            )

        # Shoe image URL - replace product image src and link href
        if 'image_url' in params:
            requested_url = self.normalize_image_url(params['image_url'])

            # Get the WordPress media library ID and actual URL for this image
            image_id, actual_url = self.get_image_id_from_url(requested_url)

            # Use the actual WordPress URL if found, otherwise fall back to requested URL
            image_url = actual_url if actual_url else requested_url

            # 1. Replace JSON imageUrl attribute
            content = re.sub(
                r'"imageUrl":"[^"]*"',
                rf'"imageUrl":"{image_url}"',
                content,
                count=1
            )

            # 2. Replace JSON imageId attribute (if we found the ID)
            if image_id:
                content = re.sub(
                    r'"imageId":\d+',
                    rf'"imageId":{image_id}',
                    content,
                    count=1
                )

            # 3. Replace HTML src in the product card specifically
            content = re.sub(
                r'(<div class="wp-block-stackable-image[^>]*>.*?<img class="stk-img[^"]*"[^>]+src=")[^"]+(")',
                rf'\1{image_url}\2',
                content,
                count=1,
                flags=re.DOTALL
            )

            # 4. Replace HTML wp-image-XXXX class (if we found the ID)
            if image_id:
                content = re.sub(
                    r'(class="[^"]*\b)wp-image-\d+(\b[^"]*")',
                    rf'\1wp-image-{image_id}\2',
                    content,
                    count=1
                )

        # Review URL - replace ALL links to reviews
        if 'review_url' in params:
            review_url = params['review_url']

            # Replace image link href
            content = re.sub(
                r'(<a class="stk-link"[^>]*href=")[^"]+("[^>]*>\s*<span class="stk-img-wrapper)',
                rf'\1{review_url}\2',
                content
            )

            # Replace "Read the full Review" link in description
            # Pattern matches links containing "Read the full", "review", or "Review" (case-insensitive)
            # Handles both plain text and text wrapped in HTML tags like <strong>
            content = re.sub(
                r'(<a[^>]*href=")[^"]+("([^>]*)>(?:(?!</a>).)*?(?:Read the full|review)(?:(?!</a>).)*?</a>)',
                rf'\1{review_url}\2',
                content,
                flags=re.IGNORECASE | re.DOTALL
            )

        # Description - replace the description text before "Read the full Review"
        if 'description' in params:
            description = params['description'].replace('&quot;', '"')  # Unescape quotes

            # Pattern: <p>Some description text. <a href="...">Read the full Review</a></p>
            # We want to replace "Some description text" but keep the link
            content = re.sub(
                r'(<p class="stk-block-text__text">)([^<]+)(<a[^>]*href=[^>]*>.*?Read the full Review.*?</a></p>)',
                rf'\1{description}. \3',
                content,
                flags=re.IGNORECASE | re.DOTALL
            )

        return content

    def _handle_diagonal_header_parameters(self, content: str, params: Dict[str, str]) -> str:
        """
        Handle diagonal-header specific parameters:
        - Heading text replacement in H2 tags

        The diagonal-header block doesn't use data-param attributes,
        so we need to directly replace the H2 content.
        """
        if 'heading' in params:
            heading_text = params['heading']
            # Replace the H2 heading text
            # Pattern matches: <h2 ...>OLD TEXT</h2>
            content = re.sub(
                r'(<h2[^>]*>)[^<]+(</h2>)',
                lambda m: f'{m.group(1)}{heading_text}{m.group(2)}',
                content,
                count=1
            )

        return content

    def _handle_small_price_card_parameters(self, content: str, params: Dict[str, str]) -> str:
        """
        Handle small-price-card-2 specific parameters:
        - Shoe name text replacement
        - Manual button URLs and text replacement

        The small-price-card-2 block displays a shoe image with name and 1-2 buy buttons.
        """
        # Shoe name - replace the text in the centered text block
        if 'shoe_name' in params:
            shoe_name = params['shoe_name']
            # Replace shoe name in the strong tag within the centered text
            # Pattern: <strong>Shoe Name</strong>
            content = re.sub(
                r'(<p class="stk-block-text__text[^>]*><strong>)[^<]+(</strong></p>)',
                rf'\1{shoe_name}\2',
                content,
                count=1
            )

        # Button 1 URL and text
        if 'button1_url' in params:
            button1_url = params['button1_url']
            # Replace first button href
            content = re.sub(
                r'(<a class="stk-link stk-button[^>]*href=")[^"]+(")',
                rf'\1{button1_url}\2',
                content,
                count=1
            )

        if 'button1_text' in params:
            button1_text = params['button1_text']
            # Replace first button text
            content = re.sub(
                r'(<span class="stk-button__inner-text">)[^<]+(</span></a></div>\s*<!-- /wp:stackable/button -->)',
                rf'\1{button1_text}\2',
                content,
                count=1
            )

        # Button 2 URL and text (optional)
        if 'button2_url' in params:
            button2_url = params['button2_url']
            # Replace second button href
            # Find the second occurrence
            matches = list(re.finditer(r'(<a class="stk-link stk-button[^>]*href=")[^"]+(")', content))
            if len(matches) >= 2:
                # Replace second match
                start, end = matches[1].span()
                content = content[:start] + re.sub(
                    r'(<a class="stk-link stk-button[^>]*href=")[^"]+(")',
                    rf'\1{button2_url}\2',
                    content[start:end]
                ) + content[end:]

        if 'button2_text' in params:
            button2_text = params['button2_text']
            # Replace second button text
            matches = list(re.finditer(r'(<span class="stk-button__inner-text">)[^<]+(</span></a></div>\s*<!-- /wp:stackable/button -->)', content))
            if len(matches) >= 2:
                start, end = matches[1].span()
                content = content[:start] + re.sub(
                    r'(<span class="stk-button__inner-text">)[^<]+(</span></a></div>\s*<!-- /wp:stackable/button -->)',
                    rf'\1{button2_text}\2',
                    content[start:end]
                ) + content[end:]

        return content

    def _handle_intro_shoe_card_parameters(self, content: str, params: Dict[str, str]) -> str:
        """
        Handle intro-shoe-card specific parameters:
        - Weight, stack height, made_for specifications
        - Pros and cons lists
        - 4 carousel images

        Block structure:
        - Weight section (1st paragraph)
        - Stack height section (2nd paragraph)
        - Made for section (3rd paragraph)
        - Pros (4th paragraph)
        - Cons (5th paragraph)
        - 4 image carousel slots
        - Buy buttons
        """
        # Find all text paragraphs for targeted replacement
        # Pattern matches: <p class="stk-block-text__text">CONTENT</p>
        # where CONTENT can include <br> tags
        paragraph_pattern = r'<p class="stk-block-text__text">.*?</p>'
        paragraphs = list(re.finditer(paragraph_pattern, content, re.DOTALL))

        # Weight - first text paragraph
        if 'weight' in params and len(paragraphs) >= 1:
            weight_value = params['weight']
            old_paragraph = paragraphs[0].group()
            new_paragraph = f'<p class="stk-block-text__text">{weight_value}</p>'
            content = content.replace(old_paragraph, new_paragraph, 1)
            # Re-find paragraphs after replacement
            paragraphs = list(re.finditer(paragraph_pattern, content, re.DOTALL))

        # Stack height - second text paragraph
        if 'stack' in params and len(paragraphs) >= 2:
            stack_value = params['stack']
            old_paragraph = paragraphs[1].group()
            new_paragraph = f'<p class="stk-block-text__text">{stack_value}</p>'
            content = content[:paragraphs[1].start()] + new_paragraph + content[paragraphs[1].end():]
            # Re-find paragraphs after replacement
            paragraphs = list(re.finditer(paragraph_pattern, content, re.DOTALL))

        # Made for - third text paragraph
        if 'made_for' in params and len(paragraphs) >= 3:
            made_for_value = params['made_for']
            old_paragraph = paragraphs[2].group()
            new_paragraph = f'<p class="stk-block-text__text">{made_for_value}</p>'
            content = content[:paragraphs[2].start()] + new_paragraph + content[paragraphs[2].end():]
            # Re-find paragraphs after replacement
            paragraphs = list(re.finditer(paragraph_pattern, content, re.DOTALL))

        # Pros - fourth text paragraph
        if 'pros' in params and len(paragraphs) >= 4:
            pros_value = params['pros']
            old_paragraph = paragraphs[3].group()
            new_paragraph = f'<p class="stk-block-text__text">{pros_value}</p>'
            content = content[:paragraphs[3].start()] + new_paragraph + content[paragraphs[3].end():]
            # Re-find paragraphs after replacement
            paragraphs = list(re.finditer(paragraph_pattern, content, re.DOTALL))

        # Cons - fifth text paragraph
        if 'cons' in params and len(paragraphs) >= 5:
            cons_value = params['cons']
            old_paragraph = paragraphs[4].group()
            new_paragraph = f'<p class="stk-block-text__text">{cons_value}</p>'
            content = content[:paragraphs[4].start()] + new_paragraph + content[paragraphs[4].end():]

        # Handle carousel images (image1, image2, image3, image4)
        for i in range(1, 5):
            image_param = f'image{i}'
            if image_param in params:
                requested_url = self.normalize_image_url(params[image_param])
                image_id, actual_url = self.get_image_id_from_url(requested_url)
                image_url = actual_url if actual_url else requested_url

                # Find the i-th image block in the carousel
                image_blocks = list(re.finditer(r'<div class="wp-block-stackable-image[^>]*stk-[a-f0-9]+[^>]*>', content))
                if i <= len(image_blocks):
                    # Get the image block to replace
                    block_start = image_blocks[i-1].start()
                    # Find the closing </div> for this image block
                    block_end_match = re.search(r'</div>\s*<!-- /wp:stackable/image -->', content[block_start:])
                    if block_end_match:
                        block_end = block_start + block_end_match.end()
                        block_content = content[block_start:block_end]

                        # Add the image element if it doesn't exist
                        if '<img' not in block_content:
                            # Insert image before closing div
                            insert_pos = block_content.rfind('</div>')
                            if image_id:
                                img_html = f'<img class="stk-img wp-image-{image_id}" src="{image_url}" alt=""/>'
                            else:
                                img_html = f'<img class="stk-img" src="{image_url}" alt=""/>'
                            block_content = block_content[:insert_pos] + img_html + block_content[insert_pos:]
                        else:
                            # Update existing image src and class
                            block_content = re.sub(
                                r'<img class="stk-img[^"]*"[^>]+src="[^"]*"',
                                f'<img class="stk-img wp-image-{image_id}" src="{image_url}"' if image_id else f'<img class="stk-img" src="{image_url}"',
                                block_content
                            )

                        content = content[:block_start] + block_content + content[block_end:]

        return content

    def convert_markdown_bold(self, text: str) -> str:
        """Convert markdown bold **text** to HTML <strong> tags"""
        return re.sub(r'\*\*([^\*]+)\*\*', r'<strong>\1</strong>', text)

    def convert_markdown_links(self, text: str) -> str:
        """Convert markdown links [text](url) to HTML <a> tags"""
        return re.sub(r'\[([^\]]+)\]\(([^\)]+)\)', r'<a href="\2">\1</a>', text)

    def convert_paragraph(self, text: str) -> str:
        """Convert paragraph text to WordPress paragraph block"""
        # Convert markdown syntax
        text = self.convert_markdown_links(text)
        text = self.convert_markdown_bold(text)

        # Use basic paragraph block
        return f'<!-- wp:paragraph -->\n<p>{text}</p>\n<!-- /wp:paragraph -->\n'

    def convert_list(self, items: List[str], ordered: bool = False) -> str:
        """Convert list items to WordPress list block"""
        list_tag = 'ol' if ordered else 'ul'
        # WordPress requires {"ordered":true} attribute for numbered lists
        block_attrs = ' {"ordered":true}' if ordered else ''
        list_html = [f'<!-- wp:list{block_attrs} -->\n<{list_tag}>']

        for item in items:
            # Convert markdown in list items
            item = self.convert_markdown_links(item)
            item = self.convert_markdown_bold(item)
            list_html.append(f'<li>{item}</li>')

        list_html.append(f'</{list_tag}>\n<!-- /wp:list -->\n')
        return '\n'.join(list_html)

    def convert_heading(self, level: int, text: str) -> str:
        """Convert heading to WordPress heading block"""
        return f'<!-- wp:heading {{"level":{level}}} -->\n<h{level} class="wp-block-heading">{text}</h{level}>\n<!-- /wp:heading -->\n'

    def is_table_row(self, line: str) -> bool:
        """Check if a line is a markdown table row (starts and ends with |)"""
        stripped = line.strip()
        return stripped.startswith('|') and stripped.endswith('|')

    def is_table_separator(self, line: str) -> bool:
        """Check if a line is a markdown table separator (contains |---|)"""
        stripped = line.strip()
        if not stripped.startswith('|') or not stripped.endswith('|'):
            return False
        # Check if it contains only |, -, spaces, and colons
        return re.match(r'^\|[\s|\-:]+\|$', stripped) is not None

    def parse_table_row(self, line: str) -> List[str]:
        """Parse a markdown table row and return cell contents"""
        # Remove leading/trailing |
        stripped = line.strip()
        if stripped.startswith('|'):
            stripped = stripped[1:]
        if stripped.endswith('|'):
            stripped = stripped[:-1]
        # Split by | and strip whitespace
        cells = [cell.strip() for cell in stripped.split('|')]
        return cells

    def convert_table(self, table_lines: List[str]) -> str:
        """Convert markdown table to WordPress table block"""
        if len(table_lines) < 2:
            return ""

        # Parse header row
        header_cells = self.parse_table_row(table_lines[0])

        # Skip separator row (index 1)
        # Parse data rows (from index 2 onwards)
        data_rows = []
        for table_line in table_lines[2:]:
            if self.is_table_row(table_line):
                cells = self.parse_table_row(table_line)
                data_rows.append(cells)

        # Build HTML table
        table_html = ['<!-- wp:table -->\n<figure class="wp-block-table"><table>']

        # Add header
        table_html.append('<thead>\n<tr>')
        for cell in header_cells:
            # Convert markdown in header cells
            cell = self.convert_markdown_links(cell)
            cell = self.convert_markdown_bold(cell)
            table_html.append(f'<th>{cell}</th>')
        table_html.append('</tr>\n</thead>')

        # Add body rows
        if data_rows:
            table_html.append('\n<tbody>')
            for row in data_rows:
                table_html.append('\n<tr>')
                for cell in row:
                    # Convert markdown in body cells
                    cell = self.convert_markdown_links(cell)
                    cell = self.convert_markdown_bold(cell)
                    table_html.append(f'<td>{cell}</td>')
                table_html.append('</tr>')
            table_html.append('\n</tbody>')

        table_html.append('\n</table></figure>\n<!-- /wp:table -->\n')
        return ''.join(table_html)

    def convert_content(self, file_path: str, output_path: str):
        """
        Convert markdown with placeholders to WordPress blocks

        Args:
            file_path: Input markdown file with placeholders
            output_path: Output JSON file with WordPress blocks
        """
        print(f"\n📄 Converting: {file_path}")

        # Read markdown file
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Extract front matter
        front_matter = {}
        body = content
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                try:
                    front_matter = yaml.safe_load(parts[1])
                    body = parts[2].lstrip('\n')
                except yaml.YAMLError:
                    print("⚠️  Warning: Could not parse YAML front matter")

        # Convert markdown to WordPress blocks
        lines = body.split('\n')
        html_blocks = []

        # Flush functions for batching content
        current_paragraph = []
        current_list = []
        current_table = []
        list_ordered = False

        def flush_paragraph():
            if current_paragraph:
                text = '\n'.join(current_paragraph).strip()
                if text:
                    html_blocks.append(self.convert_paragraph(text))
                current_paragraph.clear()

        def flush_list():
            if current_list:
                html_blocks.append(self.convert_list(current_list, list_ordered))
                current_list.clear()

        def flush_table():
            if current_table:
                html_blocks.append(self.convert_table(current_table))
                current_table.clear()

        i = 0
        while i < len(lines):
            line = lines[i]

            # Check for placeholder
            placeholder_data = self.parse_placeholder(line)
            if placeholder_data:
                flush_paragraph()
                flush_list()
                flush_table()

                block_slug, params = placeholder_data
                print(f"  → Converting {block_slug} block")

                # Expand reusable block with parameters
                expanded_block = self.expand_reusable_block(block_slug, params)
                html_blocks.append(expanded_block + '\n')

                i += 1
                continue

            # Process headings (H1, H2, H3, H4 - H2 normally handled by placeholders but support direct markdown too)
            if line.startswith('# '):
                flush_paragraph()
                flush_list()
                flush_table()
                html_blocks.append(self.convert_heading(1, line[2:].strip()))
                i += 1
                continue
            elif line.startswith('## '):
                flush_paragraph()
                flush_list()
                flush_table()
                html_blocks.append(self.convert_heading(2, line[3:].strip()))
                i += 1
                continue
            elif line.startswith('### '):
                flush_paragraph()
                flush_list()
                flush_table()
                html_blocks.append(self.convert_heading(3, line[4:].strip()))
                i += 1
                continue
            elif line.startswith('#### '):
                flush_paragraph()
                flush_list()
                flush_table()
                html_blocks.append(self.convert_heading(4, line[5:].strip()))
                i += 1
                continue

            # Process tables
            if self.is_table_row(line):
                flush_paragraph()
                flush_list()
                current_table.append(line)
                i += 1
                continue
            elif current_table and (self.is_table_separator(line) or self.is_table_row(line)):
                # Continue accumulating table rows
                current_table.append(line)
                i += 1
                continue
            elif current_table:
                # Non-table content after table - flush the table
                flush_table()

            # Process lists
            if re.match(r'^[-*]\s+', line):
                flush_paragraph()
                current_list.append(re.sub(r'^[-*]\s+', '', line))
                list_ordered = False
                i += 1
                continue
            elif re.match(r'^\d+\.\s+', line):
                flush_paragraph()
                current_list.append(re.sub(r'^\d+\.\s+', '', line))
                list_ordered = True
                i += 1
                continue

            # Process paragraphs
            if line.strip():
                # If we have an active list and encounter non-list content, flush the list first
                if current_list:
                    flush_list()
                current_paragraph.append(line)
            else:
                # Empty line: flush paragraph, list, and table
                flush_paragraph()
                flush_list()
                flush_table()

            i += 1

        # Flush remaining content
        flush_paragraph()
        flush_list()
        flush_table()

        # Combine blocks
        full_html = ''.join(html_blocks)

        # Create WordPress post structure
        post_data = {
            'title': front_matter.get('title', ''),
            'excerpt': front_matter.get('excerpt', ''),
            'content': full_html,
            'status': 'draft',
            'categories': self._get_category_ids(front_matter.get('category')),
            'tags': self._get_tag_ids(front_matter.get('tags', [])),
        }

        # Handle featured image - look up WordPress media ID from URL
        featured_image_url = front_matter.get('featured_image', '')
        if featured_image_url:
            featured_media_id, actual_url = self.get_image_id_from_url(featured_image_url)
            if featured_media_id:
                post_data['featured_media'] = featured_media_id
                print(f"  → Featured image media ID: {featured_media_id}")
            else:
                print(f"  ⚠️  Warning: Could not find media ID for featured image: {featured_image_url}")
                print(f"     The featured image may not be set on the published post.")

        # Write output JSON
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(post_data, f, indent=2, ensure_ascii=False)

        print(f"\n✅ Conversion complete!")
        print(f"📦 Output: {output_path}")
        print(f"   - Title: {post_data['title']}")
        print(f"   - Blocks: {full_html.count('<!-- wp:')}")

    def _get_category_ids(self, category_name: Optional[str]) -> List[int]:
        """Map category name to WordPress category ID"""
        category_mapping = {
            'reviews': [19],
            'advice': [4],
            'roundups': [42],
            'comparisons': [43]
        }
        return category_mapping.get(category_name, [])

    def _get_tag_ids(self, tag_names: List[str]) -> List[int]:
        """Map tag names to WordPress tag IDs"""
        # This is a placeholder - you'd need to load actual tag mappings from WordPress
        return []


def main():
    """CLI entry point"""
    parser = argparse.ArgumentParser(
        description='Convert markdown with placeholders to WordPress blocks'
    )
    parser.add_argument('input_file', help='Input markdown file with placeholders')
    parser.add_argument('--output', '-o', default='post-draft.json', help='Output JSON file')
    parser.add_argument('--post-url', help='Blog post URL for Skimlinks sref parameter')

    args = parser.parse_args()

    # Create converter and process
    converter = PlaceholderConverter(post_url=args.post_url)
    converter.convert_content(args.input_file, args.output)

    print(f"\n💡 Next step: Publish to WordPress")
    print(f"  python3 .claude/skills/wordpress-publishing/scripts/publish_to_wordpress.py {args.output} --status draft")


if __name__ == '__main__':
    main()
