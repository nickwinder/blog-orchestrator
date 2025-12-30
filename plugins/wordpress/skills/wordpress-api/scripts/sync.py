#!/usr/bin/env python3
"""
WordPress Content Sync Script
Downloads posts from WordPress and saves them locally as markdown and JSON.
"""

import os
import sys
import json
import requests
from requests.auth import HTTPBasicAuth
import argparse
from pathlib import Path
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))
from env_loader import get_wordpress_credentials

def get_all_posts(site_url, username, app_password, per_page=100):
    """Fetch all published posts from WordPress."""
    posts = []
    page = 1

    # Check for server-level HTTP auth
    http_auth = None
    http_user = os.getenv('WORDPRESS_HTTP_AUTH_USER')
    http_pass = os.getenv('WORDPRESS_HTTP_AUTH_PASS')
    if http_user and http_pass:
        http_auth = HTTPBasicAuth(http_user, http_pass)

    # Build auth headers for WordPress API
    import base64
    wp_credentials = base64.b64encode(f"{username}:{app_password}".encode()).decode()
    headers = {"Authorization": f"Basic {wp_credentials}"}

    while True:
        url = f"{site_url}/wp-json/wp/v2/posts"
        params = {
            'per_page': per_page,
            'page': page,
            'status': 'publish',
            '_fields': 'id,title,content,excerpt,date,modified,slug,categories,tags,featured_media,yoast_head_json'
        }

        response = requests.get(url, params=params, headers=headers, auth=http_auth)

        if response.status_code != 200:
            print(f"Error fetching posts (page {page}): {response.status_code}")
            break

        page_posts = response.json()
        if not page_posts:
            break

        posts.extend(page_posts)
        print(f"Fetched page {page} ({len(page_posts)} posts)")
        page += 1

    return posts

def convert_html_to_markdown(html_content):
    """Basic HTML to Markdown conversion."""
    # This is a simplified version - you may want to use html2text library
    import re

    # Remove WordPress blocks JSON comments
    content = re.sub(r'<!-- wp:.*? -->', '', html_content)
    content = re.sub(r'<!-- /wp:.*? -->', '', content)

    # Convert headings
    content = re.sub(r'<h2>(.*?)</h2>', r'## \1', content)
    content = re.sub(r'<h3>(.*?)</h3>', r'### \1', content)

    # Convert paragraphs
    content = re.sub(r'<p>(.*?)</p>', r'\1\n\n', content)

    # Convert lists
    content = re.sub(r'<li>(.*?)</li>', r'- \1', content)
    content = re.sub(r'<ul>|</ul>', '', content)

    # Convert strong/em
    content = re.sub(r'<strong>(.*?)</strong>', r'**\1**', content)
    content = re.sub(r'<em>(.*?)</em>', r'*\1*', content)

    # Remove remaining HTML tags
    content = re.sub(r'<[^>]+>', '', content)

    # Clean up extra newlines
    content = re.sub(r'\n{3,}', '\n\n', content)

    return content.strip()

def save_post_as_markdown(post, output_dir):
    """Save WordPress post as markdown file with front matter."""
    slug = post.get('slug', f"post-{post['id']}")
    filename = f"{slug}.md"
    filepath = Path(output_dir) / filename

    # Extract metadata
    title = post.get('title', {}).get('rendered', 'Untitled')
    excerpt = post.get('excerpt', {}).get('rendered', '')
    excerpt = convert_html_to_markdown(excerpt)[:160]  # Limit to 160 chars

    # Convert content
    content_html = post.get('content', {}).get('rendered', '')
    content_md = convert_html_to_markdown(content_html)

    # Get SEO data from Yoast
    yoast = post.get('yoast_head_json', {})
    seo_title = yoast.get('title', title)
    seo_description = yoast.get('description', excerpt)

    # Build front matter
    front_matter = f"""---
title: "{title}"
excerpt: "{excerpt}"
date: "{post.get('date', '')}"
modified: "{post.get('modified', '')}"
wordpress_id: {post['id']}
slug: "{slug}"
categories: {post.get('categories', [])}
tags: {post.get('tags', [])}
featured_media: {post.get('featured_media', '')}
seo_title: "{seo_title}"
seo_description: "{seo_description}"
---

"""

    # Write file
    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(front_matter)
        f.write(content_md)

    print(f"✓ Saved: {filename}")
    return filepath

def save_post_as_json(post, output_dir):
    """Save WordPress post data as JSON (for block structure preservation)."""
    slug = post.get('slug', f"post-{post['id']}")
    filename = f"{slug}.json"
    filepath = Path(output_dir) / filename

    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(post, f, indent=2, ensure_ascii=False)

    return filepath

def main():
    parser = argparse.ArgumentParser(description='Sync content from WordPress to local files')
    parser.add_argument('--output', '-o', default='content/website/posts',
                        help='Output directory for downloaded posts')
    parser.add_argument('--download-all', action='store_true',
                        help='Download all published posts')
    parser.add_argument('--limit', type=int,
                        help='Limit number of posts to download')
    parser.add_argument('--format', choices=['markdown', 'json', 'both'], default='both',
                        help='Output format')

    args = parser.parse_args()

    # Load credentials
    site_url, username, app_password = get_wordpress_credentials()

    # Create output directory
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"📥 Downloading posts from {site_url}")
    print(f"📁 Output directory: {output_dir}")

    # Fetch posts
    posts = get_all_posts(site_url, username, app_password)

    if args.limit:
        posts = posts[:args.limit]

    print(f"\n✓ Found {len(posts)} published posts")
    print(f"⏳ Syncing to local files...\n")

    # Save posts
    for i, post in enumerate(posts, 1):
        print(f"[{i}/{len(posts)}] ", end='')

        if args.format in ['markdown', 'both']:
            save_post_as_markdown(post, output_dir)

        if args.format in ['json', 'both']:
            save_post_as_json(post, output_dir)

    print(f"\n✓ Sync complete! Downloaded {len(posts)} posts to {output_dir}")
    print(f"  - Markdown files: {len(posts)}")
    print(f"  - JSON files: {len(posts)}")

if __name__ == '__main__':
    main()
