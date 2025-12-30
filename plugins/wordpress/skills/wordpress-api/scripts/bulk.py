#!/usr/bin/env python3
"""
WordPress Bulk Operations via REST API

Batch operations for efficient management of multiple posts, including bulk updates,
bulk deletions, and bulk category/tag assignments.

USAGE:
    # Bulk update posts to published status
    python3 bulk.py bulk-update --status publish --limit 10

    # Bulk delete all draft posts
    python3 bulk.py bulk-delete-drafts --force

    # Bulk assign category to posts
    python3 bulk.py bulk-assign-category --post-ids "1,2,3,4,5" --category-id 12

    # Bulk add tags to posts
    python3 bulk.py bulk-add-tags --post-ids "1,2,3" --tag-ids "5,6,7"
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


class WordPressBulkOperations:
    """Perform bulk operations on WordPress content via REST API"""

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

    def bulk_update_posts(
        self,
        status: Optional[str] = None,
        category_id: Optional[int] = None,
        search_status: str = 'any',
        limit: int = 100,
        verbose: bool = False
    ) -> Dict:
        """Bulk update posts with new status or category"""

        # First, get list of posts to update
        params = {
            'per_page': limit,
            'status': search_status
        }

        update_data = {}
        if status:
            update_data['status'] = status
        if category_id:
            update_data['categories'] = [category_id]

        if not update_data:
            print("⚠️  Warning: No update fields specified")
            return {'success': 0, 'failed': 0, 'errors': []}

        try:
            # Get posts to update
            response = requests.get(
                f"{self.api_base}/posts",
                params=params,
                headers=self.get_auth_headers(),
                timeout=30
            )

            if response.status_code != 200:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return {'success': 0, 'failed': 0, 'errors': []}

            posts = response.json()
            total = len(posts)

            if total == 0:
                print(f"⚠️  No posts found to update with status '{search_status}'")
                return {'success': 0, 'failed': 0, 'errors': []}

            print(f"\nBulk updating {total} posts...")
            success_count = 0
            failed_count = 0
            errors = []

            for i, post in enumerate(posts, 1):
                post_id = post['id']
                try:
                    update_response = requests.post(
                        f"{self.api_base}/posts/{post_id}",
                        headers=self.get_auth_headers(),
                        json=update_data,
                        timeout=30
                    )

                    if update_response.status_code == 200:
                        success_count += 1
                        if verbose:
                            print(f"  [{i}/{total}] ✓ Updated post {post_id}")
                    else:
                        failed_count += 1
                        error_msg = f"Post {post_id}: {update_response.text}"
                        errors.append(error_msg)
                        print(f"  [{i}/{total}] ✗ Failed to update post {post_id}")

                except Exception as e:
                    failed_count += 1
                    error_msg = f"Post {post_id}: {str(e)}"
                    errors.append(error_msg)
                    print(f"  [{i}/{total}] ✗ Error updating post {post_id}")

            print(f"\n✓ Bulk update completed!")
            print(f"  Success: {success_count}/{total}")
            print(f"  Failed: {failed_count}/{total}")

            return {
                'success': success_count,
                'failed': failed_count,
                'errors': errors
            }

        except Exception as e:
            print(f"✗ Error during bulk update: {e}")
            return {'success': 0, 'failed': 0, 'errors': [str(e)]}

    def bulk_delete_drafts(self, force: bool = False, limit: int = 100, dry_run: bool = False) -> Dict:
        """Bulk delete all draft posts"""

        params = {
            'per_page': limit,
            'status': 'draft'
        }

        try:
            # Get draft posts
            response = requests.get(
                f"{self.api_base}/posts",
                params=params,
                headers=self.get_auth_headers(),
                timeout=30
            )

            if response.status_code != 200:
                print(f"✗ API Error {response.status_code}: {response.text}")
                return {'success': 0, 'failed': 0, 'errors': []}

            posts = response.json()
            total = len(posts)

            if total == 0:
                print("⚠️  No draft posts found to delete")
                return {'success': 0, 'failed': 0, 'errors': []}

            if dry_run:
                print(f"\nDry run: Would delete {total} draft posts:")
                for post in posts:
                    print(f"  - ID {post['id']}: {post['title']['rendered']}")
                return {'success': 0, 'failed': 0, 'errors': [], 'dry_run_count': total}

            delete_params = {}
            if force:
                delete_params['force'] = 'true'

            print(f"\nDeleting {total} draft posts...")
            success_count = 0
            failed_count = 0
            errors = []

            for i, post in enumerate(posts, 1):
                post_id = post['id']
                try:
                    delete_response = requests.delete(
                        f"{self.api_base}/posts/{post_id}",
                        params=delete_params,
                        headers=self.get_auth_headers(),
                        timeout=30
                    )

                    if delete_response.status_code == 200:
                        success_count += 1
                        print(f"  [{i}/{total}] ✓ Deleted draft post {post_id}")
                    else:
                        failed_count += 1
                        error_msg = f"Post {post_id}: {delete_response.text}"
                        errors.append(error_msg)
                        print(f"  [{i}/{total}] ✗ Failed to delete post {post_id}")

                except Exception as e:
                    failed_count += 1
                    error_msg = f"Post {post_id}: {str(e)}"
                    errors.append(error_msg)
                    print(f"  [{i}/{total}] ✗ Error deleting post {post_id}")

            print(f"\n✓ Bulk delete completed!")
            print(f"  Success: {success_count}/{total}")
            print(f"  Failed: {failed_count}/{total}")

            return {
                'success': success_count,
                'failed': failed_count,
                'errors': errors
            }

        except Exception as e:
            print(f"✗ Error during bulk delete: {e}")
            return {'success': 0, 'failed': 0, 'errors': [str(e)]}

    def bulk_assign_category(
        self,
        post_ids: List[int],
        category_id: int,
        verbose: bool = False
    ) -> Dict:
        """Assign a category to multiple posts"""

        total = len(post_ids)

        if total == 0:
            print("⚠️  No post IDs provided")
            return {'success': 0, 'failed': 0, 'errors': []}

        print(f"\nAssigning category {category_id} to {total} posts...")
        success_count = 0
        failed_count = 0
        errors = []

        for i, post_id in enumerate(post_ids, 1):
            try:
                # Get current post
                get_response = requests.get(
                    f"{self.api_base}/posts/{post_id}",
                    headers=self.get_auth_headers(),
                    timeout=10
                )

                if get_response.status_code != 200:
                    failed_count += 1
                    error_msg = f"Post {post_id}: Could not fetch current data"
                    errors.append(error_msg)
                    print(f"  [{i}/{total}] ✗ Could not fetch post {post_id}")
                    continue

                post = get_response.json()
                categories = list(post.get('categories', []))

                # Add category if not already present
                if category_id not in categories:
                    categories.append(category_id)

                # Update post
                update_response = requests.post(
                    f"{self.api_base}/posts/{post_id}",
                    headers=self.get_auth_headers(),
                    json={'categories': categories},
                    timeout=30
                )

                if update_response.status_code == 200:
                    success_count += 1
                    if verbose:
                        print(f"  [{i}/{total}] ✓ Assigned category to post {post_id}")
                else:
                    failed_count += 1
                    error_msg = f"Post {post_id}: {update_response.text}"
                    errors.append(error_msg)
                    print(f"  [{i}/{total}] ✗ Failed to assign category to post {post_id}")

            except Exception as e:
                failed_count += 1
                error_msg = f"Post {post_id}: {str(e)}"
                errors.append(error_msg)
                print(f"  [{i}/{total}] ✗ Error assigning category to post {post_id}")

        print(f"\n✓ Category assignment completed!")
        print(f"  Success: {success_count}/{total}")
        print(f"  Failed: {failed_count}/{total}")

        return {
            'success': success_count,
            'failed': failed_count,
            'errors': errors
        }

    def bulk_add_tags(
        self,
        post_ids: List[int],
        tag_ids: List[int],
        verbose: bool = False
    ) -> Dict:
        """Add tags to multiple posts"""

        total = len(post_ids)

        if total == 0:
            print("⚠️  No post IDs provided")
            return {'success': 0, 'failed': 0, 'errors': []}

        if not tag_ids:
            print("⚠️  No tag IDs provided")
            return {'success': 0, 'failed': 0, 'errors': []}

        print(f"\nAdding {len(tag_ids)} tag(s) to {total} posts...")
        success_count = 0
        failed_count = 0
        errors = []

        for i, post_id in enumerate(post_ids, 1):
            try:
                # Get current post
                get_response = requests.get(
                    f"{self.api_base}/posts/{post_id}",
                    headers=self.get_auth_headers(),
                    timeout=10
                )

                if get_response.status_code != 200:
                    failed_count += 1
                    error_msg = f"Post {post_id}: Could not fetch current data"
                    errors.append(error_msg)
                    print(f"  [{i}/{total}] ✗ Could not fetch post {post_id}")
                    continue

                post = get_response.json()
                tags = list(post.get('tags', []))

                # Add tags if not already present
                for tag_id in tag_ids:
                    if tag_id not in tags:
                        tags.append(tag_id)

                # Update post
                update_response = requests.post(
                    f"{self.api_base}/posts/{post_id}",
                    headers=self.get_auth_headers(),
                    json={'tags': tags},
                    timeout=30
                )

                if update_response.status_code == 200:
                    success_count += 1
                    if verbose:
                        print(f"  [{i}/{total}] ✓ Added tags to post {post_id}")
                else:
                    failed_count += 1
                    error_msg = f"Post {post_id}: {update_response.text}"
                    errors.append(error_msg)
                    print(f"  [{i}/{total}] ✗ Failed to add tags to post {post_id}")

            except Exception as e:
                failed_count += 1
                error_msg = f"Post {post_id}: {str(e)}"
                errors.append(error_msg)
                print(f"  [{i}/{total}] ✗ Error adding tags to post {post_id}")

        print(f"\n✓ Tag assignment completed!")
        print(f"  Success: {success_count}/{total}")
        print(f"  Failed: {failed_count}/{total}")

        return {
            'success': success_count,
            'failed': failed_count,
            'errors': errors
        }


def main():
    parser = argparse.ArgumentParser(
        description='WordPress Bulk Operations via REST API'
    )

    subparsers = parser.add_subparsers(dest='command', help='Command to execute')

    # Bulk update command
    update_parser = subparsers.add_parser('bulk-update',
                                         help='Bulk update posts')
    update_parser.add_argument('--status',
                              choices=['draft', 'publish', 'private', 'pending'],
                              help='New status for posts')
    update_parser.add_argument('--category-id', type=int, help='Category ID to assign')
    update_parser.add_argument('--search-status', default='draft',
                              help='Status of posts to update')
    update_parser.add_argument('--limit', type=int, default=100,
                              help='Max posts to update')
    update_parser.add_argument('--verbose', action='store_true', help='Verbose output')

    # Bulk delete drafts command
    delete_parser = subparsers.add_parser('bulk-delete-drafts',
                                         help='Delete all draft posts')
    delete_parser.add_argument('--force', action='store_true',
                              help='Permanently delete (skip trash)')
    delete_parser.add_argument('--limit', type=int, default=100,
                              help='Max posts to delete')
    delete_parser.add_argument('--dry-run', action='store_true',
                              help='Show what would be deleted without deleting')

    # Bulk assign category command
    category_parser = subparsers.add_parser('bulk-assign-category',
                                           help='Assign category to posts')
    category_parser.add_argument('--post-ids', required=True,
                                help='Comma-separated post IDs')
    category_parser.add_argument('--category-id', type=int, required=True,
                                help='Category ID to assign')
    category_parser.add_argument('--verbose', action='store_true', help='Verbose output')

    # Bulk add tags command
    tags_parser = subparsers.add_parser('bulk-add-tags',
                                       help='Add tags to posts')
    tags_parser.add_argument('--post-ids', required=True,
                            help='Comma-separated post IDs')
    tags_parser.add_argument('--tag-ids', required=True,
                            help='Comma-separated tag IDs')
    tags_parser.add_argument('--verbose', action='store_true', help='Verbose output')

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

    operations = WordPressBulkOperations(site_url, username, password)

    # Execute command
    if args.command == 'bulk-update':
        if not args.status and not args.category_id:
            print("✗ Error: Must specify --status and/or --category-id")
            sys.exit(1)

        result = operations.bulk_update_posts(
            status=args.status,
            category_id=args.category_id,
            search_status=args.search_status,
            limit=args.limit,
            verbose=args.verbose
        )

        if result['errors']:
            sys.exit(1)

    elif args.command == 'bulk-delete-drafts':
        result = operations.bulk_delete_drafts(
            force=args.force,
            limit=args.limit,
            dry_run=args.dry_run
        )

        if result.get('errors') and result['errors']:
            sys.exit(1)

    elif args.command == 'bulk-assign-category':
        post_ids = [int(pid.strip()) for pid in args.post_ids.split(',')]
        result = operations.bulk_assign_category(
            post_ids=post_ids,
            category_id=args.category_id,
            verbose=args.verbose
        )

        if result['errors']:
            sys.exit(1)

    elif args.command == 'bulk-add-tags':
        post_ids = [int(pid.strip()) for pid in args.post_ids.split(',')]
        tag_ids = [int(tid.strip()) for tid in args.tag_ids.split(',')]
        result = operations.bulk_add_tags(
            post_ids=post_ids,
            tag_ids=tag_ids,
            verbose=args.verbose
        )

        if result['errors']:
            sys.exit(1)


if __name__ == '__main__':
    main()
