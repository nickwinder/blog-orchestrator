"""
Centralized environment variable loader for WordPress publishing skills.

This module provides a consistent way to load environment variables from .env files
across all WordPress publishing and content preparation scripts. It handles both
python-dotenv (preferred) and manual parsing (fallback) to ensure reliability.

Key Features:
- Tries python-dotenv first for robustness
- Falls back to manual .env parsing if dotenv unavailable
- Searches parent directories for .env file (up to git root)
- Validates required environment variables
- Provides helpful error messages
- Properly populates os.environ for downstream os.getenv() calls

Usage:
    # Load all environment variables
    from env_loader import load_env
    load_env()

    # Load with validation of required variables
    load_env(required_vars=['WORDPRESS_SITE_URL', 'WORDPRESS_USERNAME'])

    # Get WordPress credentials specifically
    from env_loader import get_wordpress_credentials
    site_url, username, password = get_wordpress_credentials()
"""

import os
import sys
from pathlib import Path


def find_env_file(start_path=None, max_depth=5):
    """
    Search for .env file in current directory and parent directories.

    Args:
        start_path: Path to start searching from (defaults to current directory)
        max_depth: Maximum number of parent directories to search

    Returns:
        Path to .env file if found, None otherwise
    """
    if start_path is None:
        start_path = Path.cwd()
    else:
        start_path = Path(start_path)

    current = start_path
    for _ in range(max_depth):
        env_file = current / '.env'
        if env_file.exists():
            return env_file

        # Stop at git root if we find it
        if (current / '.git').exists():
            env_file = current / '.env'
            if env_file.exists():
                return env_file
            break

        # Move up to parent directory
        parent = current.parent
        if parent == current:  # Reached filesystem root
            break
        current = parent

    return None


def load_env_manual(env_path):
    """
    Manually parse .env file and populate os.environ.

    This fallback function is used when python-dotenv is not available.
    It handles basic .env parsing including quote stripping.

    Args:
        env_path: Path to .env file to parse
    """
    with open(env_path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            line = line.strip()

            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue

            # Split on first '=' only
            if '=' not in line:
                continue

            key, value = line.split('=', 1)
            key = key.strip()
            value = value.strip()

            # Strip quotes (both " and ')
            if value:
                if (value.startswith('"') and value.endswith('"')) or \
                   (value.startswith("'") and value.endswith("'")):
                    value = value[1:-1]

            # Set in os.environ
            os.environ[key] = value


def load_env(required_vars=None, search_parent_dirs=True, verbose=False):
    """
    Load environment variables from .env file into os.environ.

    This is the main entry point for loading environment variables. It tries
    to use python-dotenv first, then falls back to manual parsing if unavailable.

    Args:
        required_vars: List of required environment variable names.
                      If provided, will validate and exit if any are missing.
        search_parent_dirs: Whether to search parent directories for .env file.
                           If False, only looks in current directory.
        verbose: If True, prints informational messages about loading

    Returns:
        dict: Dictionary of all environment variables (for convenience)

    Raises:
        SystemExit: If required_vars are specified and any are missing
    """
    env_loaded = False

    # Try python-dotenv first (preferred method)
    try:
        from dotenv import load_dotenv

        if search_parent_dirs:
            # Search for .env file in parent directories
            env_path = find_env_file()
            if env_path:
                load_dotenv(env_path)
                env_loaded = True
                if verbose:
                    print(f"✓ Loaded environment from: {env_path}")
            else:
                # Try current directory as fallback
                if load_dotenv():
                    env_loaded = True
                    if verbose:
                        print("✓ Loaded environment from .env in current directory")
        else:
            # Only load from current directory
            if load_dotenv():
                env_loaded = True
                if verbose:
                    print("✓ Loaded environment from .env")

    except ImportError:
        # python-dotenv not available, use manual fallback
        if verbose:
            print("⚠ python-dotenv not found, using manual .env parser")

        if search_parent_dirs:
            env_path = find_env_file()
        else:
            env_path = Path('.env')

        if env_path and env_path.exists():
            load_env_manual(env_path)
            env_loaded = True
            if verbose:
                print(f"✓ Manually loaded environment from: {env_path}")
        elif required_vars:
            print("⚠ Warning: .env file not found")

    # Validate required variables if specified
    if required_vars:
        missing = [var for var in required_vars if not os.getenv(var)]
        if missing:
            print("\n❌ Missing required environment variables:")
            for var in missing:
                print(f"   - {var}")

            print("\n📝 To fix this, create a .env file in the repository root with:")
            for var in missing:
                if var == 'WORDPRESS_SITE_URL':
                    print(f'   {var}="https://your-site.com"')
                elif var == 'WORDPRESS_USERNAME':
                    print(f'   {var}="your-username"')
                elif var == 'WORDPRESS_APP_PASSWORD':
                    print(f'   {var}="your-app-password"')
                else:
                    print(f'   {var}="your-value-here"')

            print("\n💡 See .env.example for a template")
            sys.exit(1)

    # Return dict of all environment variables for convenience
    return {k: v for k, v in os.environ.items()}


def get_wordpress_credentials(verbose=False):
    """
    Load and return WordPress credentials from environment.

    This is a convenience function that loads the .env file and validates
    that all required WordPress credentials are present.

    Optional credentials:
    - WORDPRESS_HTTP_AUTH_USER: Server-level HTTP basic auth username (for staging)
    - WORDPRESS_HTTP_AUTH_PASS: Server-level HTTP basic auth password (for staging)

    These optional credentials are used for staging environments that have
    server-level password protection. Production typically doesn't need them.

    Args:
        verbose: If True, prints informational messages

    Returns:
        tuple: (site_url, username, password) as strings

    Raises:
        SystemExit: If any WordPress credentials are missing

    Example:
        from env_loader import get_wordpress_credentials
        site_url, username, password = get_wordpress_credentials()

        # Then check for optional HTTP auth:
        http_user = os.getenv('WORDPRESS_HTTP_AUTH_USER')
        http_pass = os.getenv('WORDPRESS_HTTP_AUTH_PASS')
    """
    load_env(
        required_vars=[
            'WORDPRESS_SITE_URL',
            'WORDPRESS_USERNAME',
            'WORDPRESS_APP_PASSWORD'
        ],
        verbose=verbose
    )

    return (
        os.getenv('WORDPRESS_SITE_URL'),
        os.getenv('WORDPRESS_USERNAME'),
        os.getenv('WORDPRESS_APP_PASSWORD')
    )


# Module-level test
if __name__ == '__main__':
    print("Testing env_loader module...\n")

    # Test 1: Find .env file
    print("Test 1: Searching for .env file")
    env_path = find_env_file()
    if env_path:
        print(f"✓ Found .env at: {env_path}")
    else:
        print("✗ No .env file found")

    # Test 2: Load environment variables
    print("\nTest 2: Loading environment variables")
    try:
        env_vars = load_env(verbose=True)
        print(f"✓ Loaded {len(env_vars)} environment variables")
    except SystemExit:
        print("✗ Failed to load environment variables")
        sys.exit(1)

    # Test 3: Get WordPress credentials
    print("\nTest 3: Getting WordPress credentials")
    try:
        site_url, username, password = get_wordpress_credentials(verbose=True)
        print(f"✓ Site URL: {site_url}")
        print(f"✓ Username: {username}")
        print(f"✓ Password: {'*' * len(password)}")
    except SystemExit:
        print("✗ WordPress credentials not available")
        sys.exit(1)

    print("\n✓ All tests passed!")
