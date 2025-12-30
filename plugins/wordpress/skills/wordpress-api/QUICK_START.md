# WordPress API Quick Start

## Switching Between Environments

### Production

Edit `.env`:
```bash
WORDPRESS_SITE_URL="https://yourblog.com"
WORDPRESS_USERNAME="your-username"
WORDPRESS_APP_PASSWORD="xxxx xxxx xxxx xxxx"
# Remove or comment out HTTP auth lines if not needed
```

### Staging

If your staging site requires HTTP authentication, edit `.env`:
```bash
WORDPRESS_SITE_URL="https://staging.yourblog.com"
WORDPRESS_USERNAME="your-username"
WORDPRESS_APP_PASSWORD="xxxx xxxx xxxx xxxx"
WORDPRESS_HTTP_AUTH_USER="staging-user"
WORDPRESS_HTTP_AUTH_PASS="staging-password"
```

## Common Commands

```bash
# List recent posts
python3 scripts/posts.py list --limit 10

# Search posts
python3 scripts/posts.py search --query "keyword"

# Sync all posts to local
python3 scripts/sync.py --output content/website/posts/ --limit 50

# Create post from markdown
python3 scripts/posts.py create --file my-post.md --status draft

# Update existing post
python3 scripts/posts.py update --post-id 123 --file updated-post.md
```

## Quick Verification

Test your connection works:
```bash
python3 scripts/posts.py list --limit 3
```

You should see the 3 most recent posts from whichever environment you configured.

## Troubleshooting

**Error: "Password Protected Site"**
- Missing HTTP auth credentials for staging
- Add `WORDPRESS_HTTP_AUTH_USER` and `WORDPRESS_HTTP_AUTH_PASS` to `.env`

**Error: "401 Unauthorized"**
- WordPress credentials invalid
- Check `WORDPRESS_APP_PASSWORD` is correct

**Connection works but shows wrong site**
- Check `WORDPRESS_SITE_URL` in `.env`
- Verify you saved the file after editing

## Full Documentation

- **Complete guide**: See `STAGING_AUTH_GUIDE.md` for detailed authentication docs
- **All commands**: See main `README.md` for full command reference
- **Troubleshooting**: See `STAGING_AUTH_GUIDE.md` troubleshooting section
