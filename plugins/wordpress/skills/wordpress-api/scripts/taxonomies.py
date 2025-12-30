#!/usr/bin/env python3
"""
WordPress Taxonomies Management via REST API

Manage categories and tags including create, update, delete, and list operations.

USAGE:
    # Create category
    python3 taxonomies.py create-category --name "Reviews" --slug "reviews"

    # Create tag
    python3 taxonomies.py create-tag --name "Tutorial" --slug "tutorial"

    # List categories
    python3 taxonomies.py list-categories

    # List tags
    python3 taxonomies.py list-tags

    # Get category ID by name
    python3 taxonomies.py get-category-id --name "reviews"

    # Delete category
    python3 taxonomies.py delete-category --category-id 42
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


class WordPressTaxonomyManager:
    """Manage WordPress taxonomies (categories and tags) via REST API"""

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

    # Category operations
    def create_category(
        self,
        name: str,
        slug: Optional[str] = None,
        description: Optional[str] = None,
        parent_id: Optional[int] = None
    ) -> Optional[Dict]:
        """Create a new category"""

        data = {'name': name}

        if slug:
            data['slug'] = slug
        if description:
            data['description'] = description
        if parent_id:
            data['parent'] = parent_id

        try:
            response = requests.post(
                f"{self.api_base}/categories",
                headers=self.get_auth_headers(),
                json=data,
                timeout=30
            )

            if response.status_code == 201:
                category = response.json()
                print(f"✓ Created category: {category['name']} (ID: {category['id']})")
                print(f"  Slug: {category['slug']}")
                print(f"  Link: {category['link']}")
                return category
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error creating category: {e}")
            return None

    def list_categories(self, hide_empty: bool = False, limit: int = 100) -> List[Dict]:
        """List all categories"""

        params = {
            'per_page': limit,
            'hide_empty': hide_empty
        }

        try:
            response = requests.get(
                f"{self.api_base}/categories",
                params=params,
                headers=self.get_auth_headers(),
                timeout=30
            )

            if response.status_code == 200:
                categories = response.json()

                print(f"\nFound {len(categories)} categories:\n")
                for cat in categories:
                    post_count = cat.get('count', 0)
                    parent = f" (parent: {cat['parent']})" if cat.get('parent') else ""
                    print(f"ID: {cat['id']}")
                    print(f"  Name: {cat['name']}")
                    print(f"  Slug: {cat['slug']}")
                    print(f"  Posts: {post_count}{parent}")
                    print()

                return categories
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return []

        except Exception as e:
            print(f"✗ Error listing categories: {e}")
            return []

    def get_category_id(self, name: str) -> Optional[int]:
        """Get category ID by name"""

        try:
            response = requests.get(
                f"{self.api_base}/categories",
                params={'search': name},
                headers=self.get_auth_headers(),
                timeout=10
            )

            if response.status_code == 200:
                categories = response.json()
                for cat in categories:
                    if cat['name'].lower() == name.lower():
                        print(f"✓ Found category '{name}' with ID: {cat['id']}")
                        return cat['id']

                print(f"✗ Category '{name}' not found")
                return None
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error finding category: {e}")
            return None

    def delete_category(self, category_id: int, force: bool = False) -> bool:
        """Delete a category"""

        params = {}
        if force:
            params['force'] = 'true'

        try:
            response = requests.delete(
                f"{self.api_base}/categories/{category_id}",
                params=params,
                headers=self.get_auth_headers(),
                timeout=30
            )

            if response.status_code == 200:
                print(f"✓ Deleted category {category_id}")
                return True
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return False

        except Exception as e:
            print(f"✗ Error deleting category: {e}")
            return False

    # Tag operations
    def create_tag(
        self,
        name: str,
        slug: Optional[str] = None,
        description: Optional[str] = None
    ) -> Optional[Dict]:
        """Create a new tag"""

        data = {'name': name}

        if slug:
            data['slug'] = slug
        if description:
            data['description'] = description

        try:
            response = requests.post(
                f"{self.api_base}/tags",
                headers=self.get_auth_headers(),
                json=data,
                timeout=30
            )

            if response.status_code == 201:
                tag = response.json()
                print(f"✓ Created tag: {tag['name']} (ID: {tag['id']})")
                print(f"  Slug: {tag['slug']}")
                print(f"  Link: {tag['link']}")
                return tag
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error creating tag: {e}")
            return None

    def list_tags(self, hide_empty: bool = False, limit: int = 100) -> List[Dict]:
        """List all tags"""

        params = {
            'per_page': limit,
            'hide_empty': hide_empty
        }

        try:
            response = requests.get(
                f"{self.api_base}/tags",
                params=params,
                headers=self.get_auth_headers(),
                timeout=30
            )

            if response.status_code == 200:
                tags = response.json()

                print(f"\nFound {len(tags)} tags:\n")
                for tag in tags:
                    post_count = tag.get('count', 0)
                    print(f"ID: {tag['id']}")
                    print(f"  Name: {tag['name']}")
                    print(f"  Slug: {tag['slug']}")
                    print(f"  Posts: {post_count}")
                    print()

                return tags
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return []

        except Exception as e:
            print(f"✗ Error listing tags: {e}")
            return []

    def get_tag_id(self, name: str) -> Optional[int]:
        """Get tag ID by name"""

        try:
            response = requests.get(
                f"{self.api_base}/tags",
                params={'search': name},
                headers=self.get_auth_headers(),
                timeout=10
            )

            if response.status_code == 200:
                tags = response.json()
                for tag in tags:
                    if tag['name'].lower() == name.lower():
                        print(f"✓ Found tag '{name}' with ID: {tag['id']}")
                        return tag['id']

                print(f"✗ Tag '{name}' not found")
                return None
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return None

        except Exception as e:
            print(f"✗ Error finding tag: {e}")
            return None

    def delete_tag(self, tag_id: int, force: bool = False) -> bool:
        """Delete a tag"""

        params = {}
        if force:
            params['force'] = 'true'

        try:
            response = requests.delete(
                f"{self.api_base}/tags/{tag_id}",
                params=params,
                headers=self.get_auth_headers(),
                timeout=30
            )

            if response.status_code == 200:
                print(f"✓ Deleted tag {tag_id}")
                return True
            else:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return False

        except Exception as e:
            print(f"✗ Error deleting tag: {e}")
            return False


def main():
    parser = argparse.ArgumentParser(
        description='WordPress Taxonomies Management via REST API'
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Create category
    create_cat_parser = subparsers.add_parser('create-category', help='Create a new category')
    create_cat_parser.add_argument('--name', required=True, help='Category name')
    create_cat_parser.add_argument('--slug', help='Category slug')
    create_cat_parser.add_argument('--description', help='Category description')
    create_cat_parser.add_argument('--parent-id', type=int, help='Parent category ID')

    # List categories
    list_cat_parser = subparsers.add_parser('list-categories', help='List all categories')
    list_cat_parser.add_argument('--hide-empty', action='store_true',
                                 help='Hide categories with no posts')
    list_cat_parser.add_argument('--limit', type=int, default=100, help='Max results')

    # Get category ID
    get_cat_parser = subparsers.add_parser('get-category-id', help='Get category ID by name')
    get_cat_parser.add_argument('--name', required=True, help='Category name')

    # Delete category
    del_cat_parser = subparsers.add_parser('delete-category', help='Delete a category')
    del_cat_parser.add_argument('--category-id', type=int, required=True, help='Category ID')
    del_cat_parser.add_argument('--force', action='store_true', help='Force deletion')

    # Create tag
    create_tag_parser = subparsers.add_parser('create-tag', help='Create a new tag')
    create_tag_parser.add_argument('--name', required=True, help='Tag name')
    create_tag_parser.add_argument('--slug', help='Tag slug')
    create_tag_parser.add_argument('--description', help='Tag description')

    # List tags
    list_tag_parser = subparsers.add_parser('list-tags', help='List all tags')
    list_tag_parser.add_argument('--hide-empty', action='store_true',
                                 help='Hide tags with no posts')
    list_tag_parser.add_argument('--limit', type=int, default=100, help='Max results')

    # Get tag ID
    get_tag_parser = subparsers.add_parser('get-tag-id', help='Get tag ID by name')
    get_tag_parser.add_argument('--name', required=True, help='Tag name')

    # Delete tag
    del_tag_parser = subparsers.add_parser('delete-tag', help='Delete a tag')
    del_tag_parser.add_argument('--tag-id', type=int, required=True, help='Tag ID')
    del_tag_parser.add_argument('--force', action='store_true', help='Force deletion')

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

    manager = WordPressTaxonomyManager(site_url, username, password)

    # Execute command
    if args.command == 'create-category':
        manager.create_category(
            name=args.name,
            slug=args.slug,
            description=args.description,
            parent_id=args.parent_id
        )

    elif args.command == 'list-categories':
        manager.list_categories(
            hide_empty=args.hide_empty,
            limit=args.limit
        )

    elif args.command == 'get-category-id':
        manager.get_category_id(args.name)

    elif args.command == 'delete-category':
        manager.delete_category(
            category_id=args.category_id,
            force=args.force
        )

    elif args.command == 'create-tag':
        manager.create_tag(
            name=args.name,
            slug=args.slug,
            description=args.description
        )

    elif args.command == 'list-tags':
        manager.list_tags(
            hide_empty=args.hide_empty,
            limit=args.limit
        )

    elif args.command == 'get-tag-id':
        manager.get_tag_id(args.name)

    elif args.command == 'delete-tag':
        manager.delete_tag(
            tag_id=args.tag_id,
            force=args.force
        )


if __name__ == '__main__':
    main()
