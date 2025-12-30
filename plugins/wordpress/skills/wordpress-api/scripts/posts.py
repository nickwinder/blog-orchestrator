#!/usr/bin/env python3
"""
WordPress Posts Management via REST API

Complete post management including create, read, update, delete, search, and list operations.
Supports front matter parsing, SEO metadata, and markdown conversion.

USAGE:
    # Create post from markdown
    python3 posts.py create --file post.md --status draft

    # Update existing post
    python3 posts.py update --post-id 123 --file updated-post.md --status publish

    # Get post details
    python3 posts.py get --post-id 123 --format markdown

    # Search posts
    python3 posts.py search --query "example content" --category reviews

    # List posts
    python3 posts.py list --status publish --limit 20

    # Delete post
    python3 posts.py delete --post-id 123
"""

import argparse
import json
import sys
import yaml
import os
from pathlib import Path
from typing import Dict, List, Optional, Any
import requests
from requests.auth import HTTPBasicAuth
from datetime import datetime

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))
from env_loader import get_wordpress_credentials


class WordPressPostManager:
    """Manage WordPress posts via REST API"""

    def __init__(self, site_url: str, username: str, password: str):
        self.site_url = site_url.rstrip('/')
        self.username = username
        self.password = password
        self.api_base = f"{self.site_url}/wp-json/wp/v2"

        # Check for server-level HTTP auth credentials
        self.http_auth = None
        http_user = os.getenv('WORDPRESS_HTTP_AUTH_USER')
        http_pass = os.getenv('WORDPRESS_HTTP_AUTH_PASS')
        if http_user and http_pass:
            self.http_auth = HTTPBasicAuth(http_user, http_pass)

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

    def parse_front_matter(self, file_path: str) -> tuple[Dict, str]:
        """Parse YAML front matter and content from markdown file"""
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # Split front matter and content
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                front_matter = yaml.safe_load(parts[1]) or {}
                body = parts[2].strip()
                return front_matter, body

        # No front matter found
        return {}, content

    def get_category_id(self, category_name: str) -> Optional[int]:
        """Get category ID by name"""
        try:
            response = requests.get(
                f"{self.api_base}/categories",
                params={'search': category_name},
                headers=self.get_auth_headers(),
                auth=self.http_auth,
                timeout=10
            )

            if response.status_code == 200:
                categories = response.json()
                for cat in categories:
                    if cat['name'].lower() == category_name.lower():
                        return cat['id']
        except Exception as e:
            print(f"⚠️  Warning: Could not fetch category ID: {e}")

        return None

    def get_tag_ids(self, tag_names: List[str]) -> List[int]:
        """Get tag IDs by names, create if they don't exist"""
        tag_ids = []

        for tag_name in tag_names:
            try:
                # Search for existing tag
                response = requests.get(
                    f"{self.api_base}/tags",
                    params={'search': tag_name},
                    headers=self.get_auth_headers(),
                    auth=self.http_auth, timeout=10
                )

                if response.status_code == 200:
                    tags = response.json()
                    found = False
                    for tag in tags:
                        if tag['name'].lower() == tag_name.lower():
                            tag_ids.append(tag['id'])
                            found = True
                            break

                    # Create tag if not found
                    if not found:
                        create_response = requests.post(
                            f"{self.api_base}/tags",
                            headers=self.get_auth_headers(),
                            json={'name': tag_name},
                            timeout=10
                        )
                        if create_response.status_code == 201:
                            tag_ids.append(create_response.json()['id'])

            except Exception as e:
                print(f"⚠️  Warning: Could not process tag '{tag_name}': {e}")

        return tag_ids

    def create_post(
        self,
        file_path: Optional[str] = None,
        title: Optional[str] = None,
        content: Optional[str] = None,
        status: str = 'draft',
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        seo_title: Optional[str] = None,
        seo_description: Optional[str] = None,
        focus_keyword: Optional[str] = None,
        verbose: bool = False
    ) -> Optional[Dict]:
        """Create a new post"""

        # Parse file if provided
        if file_path:
            front_matter, body = self.parse_front_matter(file_path)

            # Use front matter values as defaults, allow overrides
            title = title or front_matter.get('title')
            content = body
            status = status or front_matter.get('status', 'draft')
            category = category or front_matter.get('category')
            tags = tags or front_matter.get('tags', [])
            seo_title = seo_title or front_matter.get('seo_title')
            seo_description = seo_description or front_matter.get('seo_description')
            focus_keyword = focus_keyword or front_matter.get('focus_keyword')

        if not title or not content:
            print("❌ Error: Title and content are required")
            return None

        # Build post data
        post_data = {
            'title': title,
            'content': content,
            'status': status
        }

        # Add category
        if category:
            category_id = self.get_category_id(category)
            if category_id:
                post_data['categories'] = [category_id]
            else:
                print(f"⚠️  Warning: Category '{category}' not found")

        # Add tags
        if tags:
            tag_ids = self.get_tag_ids(tags)
            if tag_ids:
                post_data['tags'] = tag_ids

        # Add SEO metadata
        if seo_title:
            post_data['yoast_meta_title'] = seo_title
        if seo_description:
            post_data['yoast_meta_description'] = seo_description
        if focus_keyword:
            post_data['yoast_focus_keyword'] = focus_keyword

        try:
            response = requests.post(
                f"{self.api_base}/posts",
                headers=self.get_auth_headers(),
                json=post_data,
                timeout=30
            )

            if response.status_code == 201:
                post = response.json()
                print(f"✓ Created post {post['id']}: {post['title']['rendered']}")
                print(f"  URL: {post['link']}")
                print(f"  Status: {post['status']}")

                if verbose:
                    print(f"\nPost details:")
                    print(json.dumps(post, indent=2))

                return post
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error creating post: {e}")
            return None

    def update_post(
        self,
        post_id: int,
        file_path: Optional[str] = None,
        title: Optional[str] = None,
        content: Optional[str] = None,
        status: Optional[str] = None,
        category: Optional[str] = None,
        tags: Optional[List[str]] = None,
        seo_title: Optional[str] = None,
        seo_description: Optional[str] = None,
        focus_keyword: Optional[str] = None,
        verbose: bool = False
    ) -> Optional[Dict]:
        """Update an existing post"""

        # Parse file if provided
        if file_path:
            front_matter, body = self.parse_front_matter(file_path)

            # Use front matter values as defaults, allow overrides
            title = title or front_matter.get('title')
            content = body
            status = status or front_matter.get('status')
            category = category or front_matter.get('category')
            tags = tags or front_matter.get('tags')
            seo_title = seo_title or front_matter.get('seo_title')
            seo_description = seo_description or front_matter.get('seo_description')
            focus_keyword = focus_keyword or front_matter.get('focus_keyword')

        # Build update data (only include fields that are provided)
        post_data = {}

        if title:
            post_data['title'] = title
        if content:
            post_data['content'] = content
        if status:
            post_data['status'] = status

        # Add category
        if category:
            category_id = self.get_category_id(category)
            if category_id:
                post_data['categories'] = [category_id]

        # Add tags
        if tags:
            tag_ids = self.get_tag_ids(tags)
            if tag_ids:
                post_data['tags'] = tag_ids

        # Add SEO metadata
        if seo_title:
            post_data['yoast_meta_title'] = seo_title
        if seo_description:
            post_data['yoast_meta_description'] = seo_description
        if focus_keyword:
            post_data['yoast_focus_keyword'] = focus_keyword

        if not post_data:
            print("⚠️  Warning: No fields to update")
            return None

        try:
            response = requests.post(
                f"{self.api_base}/posts/{post_id}",
                headers=self.get_auth_headers(),
                json=post_data,
                timeout=30
            )

            if response.status_code == 200:
                post = response.json()
                print(f"✓ Updated post {post['id']}: {post['title']['rendered']}")
                print(f"  URL: {post['link']}")
                print(f"  Status: {post['status']}")

                if verbose:
                    print(f"\nPost details:")
                    print(json.dumps(post, indent=2))

                return post
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error updating post: {e}")
            return None

    def get_post(
        self,
        post_id: Optional[int] = None,
        url: Optional[str] = None,
        slug: Optional[str] = None,
        format: str = 'json'
    ) -> Optional[Dict]:
        """Get a single post by ID, URL, or slug"""

        try:
            if post_id:
                # Get by ID
                response = requests.get(
                    f"{self.api_base}/posts/{post_id}",
                    headers=self.get_auth_headers(),
                    auth=self.http_auth, timeout=10
                )
            elif slug:
                # Get by slug
                response = requests.get(
                    f"{self.api_base}/posts",
                    params={'slug': slug},
                    headers=self.get_auth_headers(),
                    auth=self.http_auth, timeout=10
                )
                if response.status_code == 200:
                    posts = response.json()
                    if posts and len(posts) > 0:
                        post = posts[0]
                        self._print_post(post, format)
                        return post
                    else:
                        print(f"✗ No post found with slug: {slug}")
                        return None
            elif url:
                # Extract slug from URL
                slug = url.rstrip('/').split('/')[-1]
                return self.get_post(slug=slug, format=format)
            else:
                print("❌ Error: Must provide post_id, url, or slug")
                return None

            if response.status_code == 200:
                post = response.json()
                self._print_post(post, format)
                return post
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error fetching post: {e}")
            return None

    def _print_post(self, post: Dict, format: str):
        """Print post in specified format"""
        if format == 'json':
            print(json.dumps(post, indent=2))
        elif format == 'markdown':
            # Convert to markdown with front matter
            front_matter = {
                'title': post['title']['rendered'],
                'wordpress_id': post['id'],
                'slug': post['slug'],
                'date': post['date'],
                'modified': post['modified'],
                'status': post['status'],
                'link': post['link']
            }

            # Add SEO fields if present
            if post.get('yoast_meta_title'):
                front_matter['seo_title'] = post['yoast_meta_title']
            if post.get('yoast_meta_description'):
                front_matter['seo_description'] = post['yoast_meta_description']
            if post.get('yoast_focus_keyword'):
                front_matter['focus_keyword'] = post['yoast_focus_keyword']

            print("---")
            print(yaml.dump(front_matter, default_flow_style=False, allow_unicode=True))
            print("---")
            print()
            print(post['content']['rendered'])

    def search_posts(
        self,
        query: Optional[str] = None,
        category: Optional[str] = None,
        tag: Optional[str] = None,
        status: str = 'any',
        limit: int = 10,
        order_by: str = 'date',
        order: str = 'desc'
    ) -> List[Dict]:
        """Search for posts"""

        params = {
            'per_page': limit,
            'orderby': order_by,
            'order': order,
            'status': status
        }

        if query:
            params['search'] = query

        if category:
            category_id = self.get_category_id(category)
            if category_id:
                params['categories'] = category_id

        if tag:
            # Get tag ID
            try:
                response = requests.get(
                    f"{self.api_base}/tags",
                    params={'search': tag},
                    headers=self.get_auth_headers(),
                    auth=self.http_auth, timeout=10
                )
                if response.status_code == 200:
                    tags = response.json()
                    if tags:
                        params['tags'] = tags[0]['id']
            except Exception:
                pass

        try:
            response = requests.get(
                f"{self.api_base}/posts",
                params=params,
                headers=self.get_auth_headers(),
                auth=self.http_auth, timeout=30
            )

            if response.status_code == 200:
                posts = response.json()

                print(f"\nFound {len(posts)} posts:\n")
                for post in posts:
                    print(f"ID: {post['id']}")
                    print(f"  Title: {post['title']['rendered']}")
                    print(f"  Status: {post['status']}")
                    print(f"  Date: {post['date']}")
                    print(f"  URL: {post['link']}")
                    print()

                return posts
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return []

        except Exception as e:
            print(f"✗ Error searching posts: {e}")
            return []

    def list_posts(
        self,
        status: str = 'publish',
        limit: int = 20,
        offset: int = 0,
        category: Optional[str] = None
    ) -> List[Dict]:
        """List posts"""

        params = {
            'per_page': limit,
            'offset': offset,
            'status': status
        }

        if category:
            category_id = self.get_category_id(category)
            if category_id:
                params['categories'] = category_id

        try:
            response = requests.get(
                f"{self.api_base}/posts",
                params=params,
                headers=self.get_auth_headers(),
                auth=self.http_auth, timeout=30
            )

            if response.status_code == 200:
                posts = response.json()

                print(f"\nListing {len(posts)} posts:\n")
                for post in posts:
                    print(f"ID: {post['id']}")
                    print(f"  Title: {post['title']['rendered']}")
                    print(f"  Status: {post['status']}")
                    print(f"  Date: {post['date']}")
                    print(f"  URL: {post['link']}")
                    print()

                return posts
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return []

        except Exception as e:
            print(f"✗ Error listing posts: {e}")
            return []

    def delete_post(self, post_id: int, force: bool = False) -> bool:
        """Delete a post"""

        params = {}
        if force:
            params['force'] = 'true'

        try:
            response = requests.delete(
                f"{self.api_base}/posts/{post_id}",
                params=params,
                headers=self.get_auth_headers(),
                auth=self.http_auth, timeout=30
            )

            if response.status_code == 200:
                if force:
                    print(f"✓ Permanently deleted post {post_id}")
                else:
                    print(f"✓ Moved post {post_id} to trash")
                return True
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return False

        except Exception as e:
            print(f"✗ Error deleting post: {e}")
            return False


def main():
    parser = argparse.ArgumentParser(
        description='WordPress Posts Management via REST API'
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Create command
    create_parser = subparsers.add_parser('create', help='Create a new post')
    create_parser.add_argument('--file', help='Markdown file with front matter')
    create_parser.add_argument('--title', help='Post title')
    create_parser.add_argument('--content', help='Post content')
    create_parser.add_argument('--status', default='draft',
                               choices=['draft', 'publish', 'private', 'pending'],
                               help='Post status')
    create_parser.add_argument('--category', help='Category name')
    create_parser.add_argument('--tags', help='Comma-separated tag names')
    create_parser.add_argument('--seo-title', help='SEO meta title')
    create_parser.add_argument('--seo-description', help='SEO meta description')
    create_parser.add_argument('--focus-keyword', help='Focus keyword')
    create_parser.add_argument('--verbose', action='store_true', help='Verbose output')

    # Update command
    update_parser = subparsers.add_parser('update', help='Update an existing post')
    update_parser.add_argument('--post-id', type=int, required=True, help='Post ID to update')
    update_parser.add_argument('--file', help='Markdown file with front matter')
    update_parser.add_argument('--title', help='Post title')
    update_parser.add_argument('--status',
                               choices=['draft', 'publish', 'private', 'pending'],
                               help='Post status')
    update_parser.add_argument('--category', help='Category name')
    update_parser.add_argument('--tags', help='Comma-separated tag names')
    update_parser.add_argument('--seo-title', help='SEO meta title')
    update_parser.add_argument('--seo-description', help='SEO meta description')
    update_parser.add_argument('--focus-keyword', help='Focus keyword')
    update_parser.add_argument('--verbose', action='store_true', help='Verbose output')

    # Get command
    get_parser = subparsers.add_parser('get', help='Get a single post')
    get_parser.add_argument('--post-id', type=int, help='Post ID')
    get_parser.add_argument('--url', help='Post URL')
    get_parser.add_argument('--slug', help='Post slug')
    get_parser.add_argument('--format', default='json',
                           choices=['json', 'markdown'],
                           help='Output format')

    # Search command
    search_parser = subparsers.add_parser('search', help='Search for posts')
    search_parser.add_argument('--query', help='Search query')
    search_parser.add_argument('--category', help='Category name')
    search_parser.add_argument('--tag', help='Tag name')
    search_parser.add_argument('--status', default='any', help='Post status')
    search_parser.add_argument('--limit', type=int, default=10, help='Number of results')
    search_parser.add_argument('--order-by', default='date',
                              choices=['date', 'title', 'modified'],
                              help='Order by field')
    search_parser.add_argument('--order', default='desc',
                              choices=['asc', 'desc'],
                              help='Order direction')

    # List command
    list_parser = subparsers.add_parser('list', help='List posts')
    list_parser.add_argument('--status', default='publish', help='Post status')
    list_parser.add_argument('--limit', type=int, default=20, help='Number of posts')
    list_parser.add_argument('--offset', type=int, default=0, help='Offset for pagination')
    list_parser.add_argument('--category', help='Category name')

    # Delete command
    delete_parser = subparsers.add_parser('delete', help='Delete a post')
    delete_parser.add_argument('--post-id', type=int, required=True, help='Post ID to delete')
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

    manager = WordPressPostManager(site_url, username, password)

    # Execute command
    if args.command == 'create':
        tags = args.tags.split(',') if args.tags else None
        manager.create_post(
            file_path=args.file,
            title=args.title,
            content=args.content,
            status=args.status,
            category=args.category,
            tags=tags,
            seo_title=args.seo_title,
            seo_description=args.seo_description,
            focus_keyword=args.focus_keyword,
            verbose=args.verbose
        )

    elif args.command == 'update':
        tags = args.tags.split(',') if args.tags else None
        manager.update_post(
            post_id=args.post_id,
            file_path=args.file,
            title=args.title,
            status=args.status,
            category=args.category,
            tags=tags,
            seo_title=args.seo_title,
            seo_description=args.seo_description,
            focus_keyword=args.focus_keyword,
            verbose=args.verbose
        )

    elif args.command == 'get':
        manager.get_post(
            post_id=args.post_id,
            url=args.url,
            slug=args.slug,
            format=args.format
        )

    elif args.command == 'search':
        manager.search_posts(
            query=args.query,
            category=args.category,
            tag=args.tag,
            status=args.status,
            limit=args.limit,
            order_by=args.order_by,
            order=args.order
        )

    elif args.command == 'list':
        manager.list_posts(
            status=args.status,
            limit=args.limit,
            offset=args.offset,
            category=args.category
        )

    elif args.command == 'delete':
        manager.delete_post(
            post_id=args.post_id,
            force=args.force
        )


if __name__ == '__main__':
    main()
