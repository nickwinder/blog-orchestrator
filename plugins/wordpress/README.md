# WordPress Plugin

Complete WordPress REST API integration for blog management and automation.

## Features

This plugin provides comprehensive WordPress functionality:

- **Posts Management**: Create, update, delete, search, and publish blog posts
- **Media Library**: Upload, search, organize images and files
- **Taxonomies**: Manage categories, tags, and custom taxonomies
- **Pages**: Create and manage static pages
- **Comments**: Moderate, reply to, and manage comments
- **Users**: Manage authors and user profiles
- **Site Operations**: Get statistics, settings, and metadata
- **Bulk Operations**: Batch updates and cleanup tasks
- **Content Sync**: Backup and migration support

## Installation

```bash
/plugin install wordpress@blog-orchestrator
```

## Configuration

### Required Environment Variables

Create a `.env` file in your project root with:

```bash
# WordPress credentials
WORDPRESS_SITE_URL="https://yourblog.com"
WORDPRESS_USERNAME="your-username"
WORDPRESS_APP_PASSWORD="xxxx xxxx xxxx xxxx"
```

### Getting WordPress Application Password

1. Log into your WordPress admin panel
2. Go to **Users** → **Profile**
3. Scroll to **Application Passwords**
4. Enter a name (e.g., "Claude Code")
5. Click **Add New Application Password**
6. Copy the generated password (format: `xxxx xxxx xxxx xxxx`)
7. Add to your `.env` file

**Important**: Use the application password, NOT your WordPress login password.

### Initial Setup

After configuring your `.env` file, fetch your site's reusable blocks:

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/wordpress-api/scripts/fetch_reusable_blocks.py
```

This downloads your WordPress reusable blocks and saves them locally for use in content creation. Run this command whenever you add or update reusable blocks in WordPress.

## Components

### Skill: wordpress-api

The main skill providing all WordPress functionality.

**Location**: `skills/wordpress-api/`

**When to use**: Any WordPress operation - publishing, media management, taxonomies, comments, users, or site administration.

**Quick examples**:

```bash
# Publish a blog post
python3 ${CLAUDE_PLUGIN_ROOT}/skills/wordpress-api/scripts/posts.py create \
  --file my-post.md \
  --status draft

# Upload an image
python3 ${CLAUDE_PLUGIN_ROOT}/skills/wordpress-api/scripts/media.py upload \
  --file image.jpg \
  --title "My Image" \
  --alt "Image description"

# Search posts
python3 ${CLAUDE_PLUGIN_ROOT}/skills/wordpress-api/scripts/posts.py search \
  --query "keyword"

# Moderate comments
python3 ${CLAUDE_PLUGIN_ROOT}/skills/wordpress-api/scripts/comments.py list \
  --status hold
```

For comprehensive documentation, see: `skills/wordpress-api/SKILL.md`

## Available Scripts

All scripts are in `skills/wordpress-api/scripts/`:

- **posts.py**: Post management (create, update, delete, search, list)
- **media.py**: Media library (upload, search, update, delete)
- **taxonomies.py**: Categories and tags management
- **pages.py**: Static pages management
- **comments.py**: Comment moderation and replies
- **users.py**: User and author management
- **site.py**: Site statistics and settings
- **sync.py**: Content backup and sync
- **bulk.py**: Batch operations

## Common Workflows

### Publish a Blog Post

```bash
# 1. Create as draft
python3 ${CLAUDE_PLUGIN_ROOT}/skills/wordpress-api/scripts/posts.py create \
  --file content/my-post.md \
  --status draft

# 2. Review in WordPress admin

# 3. Publish
python3 ${CLAUDE_PLUGIN_ROOT}/skills/wordpress-api/scripts/posts.py update \
  --post-id 12345 \
  --status publish
```

### Upload and Use Image

```bash
# 1. Upload
python3 ${CLAUDE_PLUGIN_ROOT}/skills/wordpress-api/scripts/media.py upload \
  --file images/featured-image.jpg \
  --title "Featured Image" \
  --alt "Descriptive alt text"

# Returns Media ID and URL

# 2. Add to post front matter
featured_image: "https://yourblog.com/wp-content/uploads/2025/01/featured-image.jpg"
```

### Moderate Comments

```bash
# 1. List pending comments
python3 ${CLAUDE_PLUGIN_ROOT}/skills/wordpress-api/scripts/comments.py list \
  --status hold

# 2. Reply to comment
python3 ${CLAUDE_PLUGIN_ROOT}/skills/wordpress-api/scripts/comments.py reply \
  --comment-id 789 \
  --content "Thanks for your comment!"

# 3. Approve
python3 ${CLAUDE_PLUGIN_ROOT}/skills/wordpress-api/scripts/comments.py approve \
  --comment-id 789
```

### Weekly Backup

```bash
python3 ${CLAUDE_PLUGIN_ROOT}/skills/wordpress-api/scripts/sync.py backup \
  --output backups/wordpress-$(date +%Y-%m-%d)/ \
  --include posts,pages,media,categories,tags
```

## Post Front Matter

Blog posts should include YAML front matter:

```yaml
---
title: "Blog Post Title"
excerpt: "Brief summary (160 chars max)"
category: "reviews"
tags: ["keyword1", "keyword2"]
featured_image: "https://yourblog.com/wp-content/uploads/image.jpg"
author: "Your Name"

# SEO (optional - auto-generated if missing)
seo_title: "SEO Optimized Title"
seo_description: "Meta description for search engines"
focus_keyword: "main keyword"

# Advanced (optional)
status: "draft"  # draft|publish|private
post_id: 12345   # for updates
date: "2025-02-01T10:00:00"  # for scheduling
---

Your blog post content in markdown...
```

## Markdown to WordPress Blocks

The plugin automatically converts markdown to WordPress blocks:

| Markdown | WordPress Block |
|----------|-----------------|
| `# Heading` | Heading (H1) |
| `## Heading` | Heading (H2) |
| `### Heading` | Heading (H3) |
| `Paragraph` | Paragraph |
| `- List` | Unordered List |
| `1. List` | Ordered List |
| `![alt](img.jpg)` | Image |
| `> Quote` | Quote |
| `**bold**` | Bold text |
| `*italic*` | Italic text |

## SEO Integration

The plugin auto-generates SEO metadata (Yoast compatible):

- **Meta Title**: Optimized for 50-60 characters
- **Meta Description**: Optimized for 155-160 characters
- **Focus Keyword**: Extracted from title
- **OpenGraph**: Facebook/social sharing metadata

You can override by providing SEO fields in front matter.

## Troubleshooting

### "Missing environment variables"

**Fix**: Ensure `.env` file exists with all required variables:
```bash
WORDPRESS_SITE_URL="https://yourblog.com"
WORDPRESS_USERNAME="username"
WORDPRESS_APP_PASSWORD="xxxx xxxx xxxx xxxx"
```

### "Failed to authenticate"

**Fix**:
1. Verify WordPress application password is correct
2. Test connection: `python3 scripts/site.py test`
3. Regenerate application password if needed

### "Category does not exist"

**Fix**:
1. List categories: `python3 scripts/taxonomies.py list-categories`
2. Create if needed: `python3 scripts/taxonomies.py create-category --name "Category Name"`

### "Image upload failed"

**Fix**:
1. Check file size (depends on WordPress host, usually 2MB-128MB)
2. Verify file type is allowed (jpg, png, gif, pdf)
3. Ensure file is readable

## Requirements

- Python 3.7+
- WordPress 4.7+ with REST API enabled
- WordPress Application Password configured
- Dependencies: `requests`, `python-dotenv` (installed automatically)

## Dependencies

Install Python dependencies:

```bash
pip install -r ${CLAUDE_PLUGIN_ROOT}/skills/wordpress-api/requirements.txt
```

## Advanced Features

### Scheduled Publishing

Schedule posts for future publication:

```bash
python3 scripts/posts.py create \
  --file post.md \
  --status future \
  --date "2025-03-01T09:00:00"
```

### Custom Post Types

If your WordPress has custom post types:

```bash
python3 scripts/posts.py create \
  --file product.md \
  --post-type products
```

### Custom Fields (ACF)

Add Advanced Custom Fields data in front matter:

```yaml
---
title: "Post Title"
custom_fields:
  field_name: "field_value"
  rating: 4.5
  price: 99
---
```

### Batch Operations

Bulk update multiple posts:

```bash
python3 scripts/bulk.py update-posts \
  --category reviews \
  --add-tag "updated-2025"
```

Clean unused media (with dry run):

```bash
python3 scripts/bulk.py clean-media \
  --unused \
  --dry-run
```

## Documentation

- **SKILL.md**: Complete skill documentation with all features
- **QUICK_START.md**: Quick reference guide
- **STAGING_AUTH_GUIDE.md**: Staging environment setup

## Support

For issues or questions:
1. Check `skills/wordpress-api/SKILL.md` for detailed documentation
2. Run `python3 scripts/site.py test` to verify connection
3. Use `--verbose` flag for debugging
4. Review WordPress REST API docs: https://developer.wordpress.org/rest-api/

## Version

WordPress Plugin v2.0.0

## License

MIT License
