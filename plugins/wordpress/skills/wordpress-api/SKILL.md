---
name: WordPress API
description: This skill should be used when working with WordPress via REST API. It provides comprehensive access to posts, media, taxonomies, pages, comments, users, and site operations - not just publishing.
---

# WordPress API

## Purpose

This skill provides complete WordPress REST API integration, enabling all WordPress operations programmatically: creating/updating content, managing media library, taxonomy management, user operations, comment moderation, and site administration.

## When to Use

Use this skill when you need to:
- **Posts**: Create, read, update, delete, search blog posts
- **Media**: Upload, search, organize WordPress media library
- **Taxonomies**: Manage categories, tags, custom taxonomies
- **Pages**: Create and manage static pages
- **Comments**: Moderate, reply to, manage comments
- **Users**: Manage authors and user profiles
- **Site**: Get site stats, settings, and metadata
- **Sync**: Download content for backup or migration
- **Bulk**: Batch operations on multiple items

## Key Capabilities

### ✅ Posts Management
- Create posts from markdown with block conversion
- Update existing posts (title, content, metadata)
- Delete posts or move to trash
- Search posts by keyword, category, date
- Schedule posts for future publication
- Manage post status (draft, publish, private)

### ✅ Media Library
- Upload images, PDFs, and other files
- Search media library by filename or alt text
- Get image URLs for all sizes (thumbnail, medium, large, full)
- Update image metadata (title, caption, alt text)
- Delete unused media
- Organize media into folders (if plugin installed)

### ✅ Taxonomy Management
- Create/update/delete categories
- Create/update/delete tags
- Assign taxonomies to posts
- Get category/tag IDs by name
- Manage custom taxonomies (if registered)

### ✅ Pages
- Create static pages (About, Contact, etc.)
- Update page content and templates
- Manage page hierarchy (parent/child)
- Set page-specific settings

### ✅ Comments
- Get all comments for moderation
- Reply to reader comments
- Approve or mark as spam
- Delete spam comments
- Get comment counts per post

### ✅ Users & Authors
- List all site users
- Get author information
- Update author profiles
- Manage user roles (if permissions allow)

### ✅ Site Operations
- Get site statistics (total posts, pages, comments)
- Fetch site settings and metadata
- Get WordPress version info
- Check REST API health

### ✅ Bulk Operations
- Batch update multiple posts
- Bulk delete old drafts
- Mass category assignment
- Bulk media library cleanup

### ✅ Content Sync
- Download all posts for backup
- Export media library inventory
- Sync local files with WordPress
- Migration support

## How to Use

### Environment Setup

The skill automatically loads credentials from `.env`:

```bash
# Required in .env
WORDPRESS_SITE_URL="https://yourblog.com"
WORDPRESS_USERNAME="your-username"
WORDPRESS_APP_PASSWORD="your-app-password"
```

**No manual configuration needed** - scripts find `.env` automatically.

### Quick Start Examples

**Publish a blog post:**
```bash
python3 .claude/skills/wordpress-api/scripts/posts.py create \
  --file content/in-progress/my-post.md \
  --status draft
```

**Update existing post:**
```bash
python3 .claude/skills/wordpress-api/scripts/posts.py update \
  --post-id 12345 \
  --file content/in-progress/my-post.md \
  --status publish
```

**Search for posts:**
```bash
python3 .claude/skills/wordpress-api/scripts/posts.py search \
  --query "your keyword" \
  --category your-category
```

**Upload image:**
```bash
python3 .claude/skills/wordpress-api/scripts/media.py upload \
  --file images/my-image.jpg \
  --title "Image Title" \
  --alt "Descriptive alt text for SEO"
```

**Search media library:**
```bash
python3 .claude/skills/wordpress-api/scripts/media.py search \
  --query "keyword"
```

**Create category:**
```bash
python3 .claude/skills/wordpress-api/scripts/taxonomies.py create-category \
  --name "Category Name" \
  --slug "category-slug" \
  --description "Category description"
```

**Get all comments:**
```bash
python3 .claude/skills/wordpress-api/scripts/comments.py list \
  --status hold \
  --limit 50
```

**Reply to comment:**
```bash
python3 .claude/skills/wordpress-api/scripts/comments.py reply \
  --comment-id 789 \
  --content "Thanks for your comment! Here's the answer to your question..."
```

**Get site stats:**
```bash
python3 .claude/skills/wordpress-api/scripts/site.py stats
```

**Sync all posts:**
```bash
python3 .claude/skills/wordpress-api/scripts/sync.py download \
  --type posts \
  --output content/website/posts/
```

## Initial Setup

After configuring your `.env` file, fetch your site's reusable blocks:

```bash
python3 .claude/skills/wordpress-api/scripts/fetch_reusable_blocks.py
```

This downloads your WordPress reusable blocks and saves them locally for use in content creation.

## Scripts Reference

### posts.py - Post Management

**Create post:**
```bash
python3 scripts/posts.py create --file post.md [options]

Options:
  --status draft|publish|private|future
  --date "2025-02-01T10:00:00" (for scheduled posts)
  --category "reviews"
  --tags "example,tutorial"
  --featured-image-id 123
  --verbose
```

**Update post:**
```bash
python3 scripts/posts.py update --post-id 12345 [options]

Options:
  --file post.md (update content)
  --title "New Title"
  --status publish
  --category "roundups"
  --verbose
```

**Get post:**
```bash
python3 scripts/posts.py get --post-id 12345
  --format json|markdown
```

**Search posts:**
```bash
python3 scripts/posts.py search [options]

Options:
  --query "search term"
  --category category-name
  --tag tag-name
  --author author-name
  --status publish|draft|any
  --limit 50
  --order-by date|title|modified
```

**Delete post:**
```bash
python3 scripts/posts.py delete --post-id 12345
  --force (permanently delete, skip trash)
```

**List posts:**
```bash
python3 scripts/posts.py list [options]

Options:
  --status publish|draft|any
  --limit 100
  --offset 0
  --category reviews
```

### media.py - Media Library

**Upload file:**
```bash
python3 scripts/media.py upload --file image.jpg [options]

Options:
  --title "Image Title"
  --alt "Alt text for SEO"
  --caption "Image caption"
  --description "Longer description"
```

**Search media:**
```bash
python3 scripts/media.py search --query "altra"
  --limit 50
  --mime-type image/jpeg
```

**List media:**
```bash
python3 scripts/media.py list
  --limit 100
  --order-by date|title
  --order desc|asc
```

**Get media details:**
```bash
python3 scripts/media.py get --media-id 456
  --show-sizes (display all image sizes)
```

**Update media metadata:**
```bash
python3 scripts/media.py update --media-id 456
  --title "New Title"
  --alt "New alt text"
  --caption "New caption"
```

**Delete media:**
```bash
python3 scripts/media.py delete --media-id 456
  --force (skip trash)
```

### taxonomies.py - Categories & Tags

**Create category:**
```bash
python3 scripts/taxonomies.py create-category
  --name "Category Name"
  --slug "category-slug"
  --description "Category description"
  --parent-id 10 (optional, for sub-categories)
```

**Create tag:**
```bash
python3 scripts/taxonomies.py create-tag
  --name "Tag Name"
  --slug "tag-slug"
  --description "Tag description"
```

**List categories:**
```bash
python3 scripts/taxonomies.py list-categories
  --hide-empty (exclude categories with no posts)
```

**List tags:**
```bash
python3 scripts/taxonomies.py list-tags
  --limit 100
```

**Get category ID by name:**
```bash
python3 scripts/taxonomies.py get-category-id --name "reviews"
```

**Get tag ID by name:**
```bash
python3 scripts/taxonomies.py get-tag-id --name "tutorial"
```

**Delete category:**
```bash
python3 scripts/taxonomies.py delete-category --category-id 42
```

### pages.py - Static Pages

**Create page:**
```bash
python3 scripts/pages.py create --file page.md [options]

Options:
  --status publish|draft
  --parent-id 10 (for child pages)
  --template page-templates/full-width.php
```

**Update page:**
```bash
python3 scripts/pages.py update --page-id 987
  --file page.md
  --status publish
```

**List pages:**
```bash
python3 scripts/pages.py list
  --parent 0 (top-level pages only)
```

**Delete page:**
```bash
python3 scripts/pages.py delete --page-id 987
```

### comments.py - Comment Management

**List comments:**
```bash
python3 scripts/comments.py list [options]

Options:
  --status hold|approve|spam|trash
  --post-id 123 (comments for specific post)
  --limit 50
```

**Reply to comment:**
```bash
python3 scripts/comments.py reply
  --comment-id 789
  --content "Your reply text here"
  --author "Your Name"
```

**Approve comment:**
```bash
python3 scripts/comments.py approve --comment-id 789
```

**Mark as spam:**
```bash
python3 scripts/comments.py spam --comment-id 789
```

**Delete comment:**
```bash
python3 scripts/comments.py delete --comment-id 789
  --force (permanently delete)
```

**Get comment:**
```bash
python3 scripts/comments.py get --comment-id 789
```

### users.py - User Management

**List users:**
```bash
python3 scripts/users.py list
  --role administrator|editor|author
```

**Get user:**
```bash
python3 scripts/users.py get --user-id 1
  --by-username Nick
```

**Update user profile:**
```bash
python3 scripts/users.py update --user-id 1
  --description "Your bio description..."
  --url "https://yourwebsite.com"
```

### site.py - Site Operations

**Get statistics:**
```bash
python3 scripts/site.py stats
# Returns: total posts, pages, comments, categories, tags, media
```

**Get site settings:**
```bash
python3 scripts/site.py settings
# Returns: site title, description, URL, timezone, date format
```

**Get WordPress version:**
```bash
python3 scripts/site.py version
```

**Test API connection:**
```bash
python3 scripts/site.py test
# Verifies credentials and REST API access
```

### sync.py - Content Sync & Backup

**Download all posts:**
```bash
python3 scripts/sync.py download
  --type posts
  --output content/website/posts/
  --format markdown
  --status publish|all
```

**Download all pages:**
```bash
python3 scripts/sync.py download
  --type pages
  --output content/website/pages/
```

**Download media inventory:**
```bash
python3 scripts/sync.py download
  --type media
  --output data/media-inventory.json
```

**Backup everything:**
```bash
python3 scripts/sync.py backup
  --output backups/wordpress-backup-2025-01-27/
  --include posts,pages,media,categories,tags,comments
```

### blocks.py - Reusable Blocks

**Fetch reusable blocks:**
```bash
python3 scripts/fetch_reusable_blocks.py
```

This fetches all reusable blocks from your WordPress site and saves them to `references/wordpress-reusable-blocks.json`. Run this whenever you add or update reusable blocks in WordPress.

### bulk.py - Batch Operations

**Bulk update posts:**
```bash
python3 scripts/bulk.py update-posts
  --category reviews
  --add-tag "updated-2025"
```

**Bulk delete drafts:**
```bash
python3 scripts/bulk.py delete-drafts
  --older-than "2024-01-01"
  --dry-run (preview only)
```

**Bulk category assignment:**
```bash
python3 scripts/bulk.py assign-category
  --tag "trail-running"
  --category "advice"
```

**Clean media library:**
```bash
python3 scripts/bulk.py clean-media
  --unused (delete media not attached to posts)
  --dry-run
```

## Post Front Matter

Every blog post should have YAML front matter:

```yaml
---
title: "Blog Post Title"
excerpt: "Brief summary (160 chars max)"
category: "your-category"
tags: ["tag1", "tag2", "tag3"]
featured_image: "https://yourblog.com/wp-content/uploads/image.jpg"
author: "Your Name"

# SEO (optional - auto-generated if missing)
seo_title: "SEO Optimized Title (50-60 chars)"
seo_description: "Meta description for search engines (155-160 chars)"
focus_keyword: "main keyword"

# Advanced (optional)
status: "draft" | "publish" | "private"
post_id: 12345  # for updates
date: "2025-02-01T10:00:00"  # for scheduling
---
```

## Block Conversion

### Markdown → WordPress Blocks

| Markdown | WordPress Block |
|----------|-----------------|
| `# Heading` | `core/heading` (H1) |
| `## Heading` | `core/heading` (H2) |
| `### Heading` | `core/heading` (H3) |
| `Paragraph` | `core/paragraph` |
| `- List item` | `core/list` (unordered) |
| `1. List item` | `core/list` (ordered) |
| `![alt](image.jpg)` | `core/image` |
| `> Quote` | `core/quote` |
| `**bold**` | Bold formatting |
| `*italic*` | Italic formatting |
| `` `code` `` | Code formatting |

### Custom Blocks

Support for custom blocks depends on your WordPress theme and installed plugins. Common custom blocks include:

- Call-to-action boxes
- Comparison tables
- Product cards
- Custom layouts

Refer to your WordPress theme documentation for available custom block types.

## WordPress Categories

Categories are blog-specific. Use category names in your front matter - IDs are resolved automatically by the skill.

To list your WordPress categories:
```bash
python3 .claude/skills/wordpress-api/scripts/taxonomies.py list-categories
```

## SEO Integration

### Auto-Generated SEO (Yoast)

If SEO fields are missing, the skill auto-generates them:

**Meta Title (50-60 chars):**
- Uses post title + year/qualifier
- Example: "Product Name Review | Expert Analysis 2025"

**Meta Description (155-160 chars):**
- Summarizes excerpt with focus keyword and CTA
- Example: "Discover why Product Name is the best choice. Read our in-depth review with expert tips and testing results."

**Focus Keyword:**
- Extracted from title
- Example: "product name" or "product category"

### Yoast SEO Fields

The skill sets these Yoast meta fields:
- `yoast_wpseo_title` - Meta title
- `yoast_wpseo_metadesc` - Meta description
- `yoast_wpseo_focuskw` - Focus keyword
- `yoast_wpseo_opengraph_title` - Facebook/social title
- `yoast_wpseo_opengraph_description` - Facebook/social description

## Common Workflows

### Workflow 1: Create & Publish Blog Post

```bash
# 1. Write markdown post (done separately)

# 2. Publish as draft
python3 scripts/posts.py create \
  --file content/in-progress/my-post.md \
  --status draft

# 3. Review in WordPress admin

# 4. Update to publish
python3 scripts/posts.py update \
  --post-id 12345 \
  --status publish
```

### Workflow 2: Upload & Use Image

```bash
# 1. Upload image
python3 scripts/media.py upload \
  --file images/my-image.jpg \
  --title "Image Title" \
  --alt "Descriptive alt text for SEO"

# Returns: Media ID 456, URL https://...

# 2. Add to post front matter
featured_image: "https://yourblog.com/wp-content/uploads/2025/01/my-image.jpg"
```

### Workflow 3: Moderate Comments

```bash
# 1. List pending comments
python3 scripts/comments.py list --status hold

# 2. Reply to reader question
python3 scripts/comments.py reply \
  --comment-id 789 \
  --content "Great question! Here's the answer you're looking for..."

# 3. Approve comment
python3 scripts/comments.py approve --comment-id 789
```

### Workflow 4: Weekly Content Backup

```bash
# Backup all content to local files
python3 scripts/sync.py backup \
  --output backups/wordpress-$(date +%Y-%m-%d)/ \
  --include posts,pages,media,categories,tags
```

### Workflow 5: Bulk Category Update

```bash
# Add "updated-2025" tag to all posts in a category
python3 scripts/bulk.py update-posts \
  --category your-category \
  --add-tag "updated-2025"
```

## Troubleshooting

### "Missing environment variables"

**Cause:** `.env` file missing or incomplete

**Fix:**
1. Check `.env` exists in project root
2. Verify format:
   ```
   WORDPRESS_SITE_URL="https://site.com"
   WORDPRESS_USERNAME="username"
   WORDPRESS_APP_PASSWORD="xxxx xxxx xxxx xxxx"
   ```
3. No spaces around `=` signs

### "Failed to authenticate"

**Cause:** Invalid credentials or application password

**Fix:**
1. Test connection: `python3 scripts/site.py test`
2. Regenerate application password in WordPress admin
3. Verify username is correct
4. Check site URL doesn't have trailing slash

### "Post not found"

**Cause:** Invalid post ID or post was deleted

**Fix:**
1. Search for post: `python3 scripts/posts.py search --query "title"`
2. List recent posts: `python3 scripts/posts.py list --limit 20`
3. Check trash: Posts may be trashed, not deleted

### "Category does not exist"

**Cause:** Category name misspelled or doesn't exist

**Fix:**
1. List categories: `python3 scripts/taxonomies.py list-categories`
2. Check spelling matches exactly (case-sensitive)
3. Create category if needed: `python3 scripts/taxonomies.py create-category --name "Reviews"`

### "Image upload failed"

**Cause:** File too large, invalid format, or permissions issue

**Fix:**
1. Check file size (WordPress default max: 2MB-128MB depending on host)
2. Verify file type (jpg, png, gif, pdf allowed)
3. Check file permissions (readable)
4. Try smaller file or different format

### "REST API disabled"

**Cause:** WordPress REST API turned off (rare)

**Fix:**
1. Contact site admin
2. Check for conflicting plugins
3. Verify WordPress version (4.7+ required)

## Configuration

### config/wordpress.json

```json
{
  "site_url": "https://yourblog.com",
  "default_author": "Your Name",
  "default_status": "draft",
  "categories": {
    "category1": 1,
    "category2": 2,
    "category3": 3
  },
  "featured_image_sizes": {
    "thumbnail": [150, 150],
    "medium": [300, 300],
    "large": [1024, 1024],
    "full": null
  },
  "media_upload_max_size": 10485760,
  "allowed_mime_types": [
    "image/jpeg",
    "image/png",
    "image/gif",
    "application/pdf"
  ]
}
```

### config/seo-templates.json

```json
{
  "category1": {
    "title_template": "{item_name} Review | {tagline}",
    "description_template": "Discover why the {item_name} is {benefit}. Read our in-depth review with expert analysis."
  },
  "category2": {
    "title_template": "Best {category} {year} | {qualifier}",
    "description_template": "Find the top {category} for {year}. Compare features, prices, and performance."
  },
  "category3": {
    "title_template": "{topic} | {qualifier}",
    "description_template": "Learn {topic} with expert tips and actionable advice."
  }
}
```

## Best Practices

### 1. Always Use Front Matter
Complete front matter prevents errors and improves SEO.

### 2. Publish as Draft First
Review in WordPress admin before making live.

### 3. Use Descriptive Filenames
`product-name-review.md` > `post-1.md`

### 4. Reference Media Library
Use existing WordPress images when possible (faster, already optimized).

### 5. Test With Verbose Mode
Use `--verbose` flag when debugging.

### 6. Regular Backups
Run weekly sync: `python3 scripts/sync.py backup`

### 7. Clean Media Library
Remove unused media monthly: `python3 scripts/bulk.py clean-media --dry-run`

### 8. Use Batch Operations Carefully
Always use `--dry-run` first for bulk operations.

## Integration with Other Skills

### SEO Content Optimization
```bash
# 1. Optimize SEO
python3 .claude/skills/seo-content-optimization/scripts/analyze_seo.py post.md

# 2. Publish to WordPress
python3 .claude/skills/wordpress-api/scripts/posts.py create --file post.md
```

### Content Calendar
```bash
# 1. Check calendar
python3 .claude/skills/content-calendar-management/scripts/manage_calendar.py --view

# 2. Publish scheduled post
python3 .claude/skills/wordpress-api/scripts/posts.py create \
  --file post.md \
  --status future \
  --date "2025-02-01T10:00:00"
```

### Content Repurposer
```bash
# 1. Publish blog post
python3 .claude/skills/wordpress-api/scripts/posts.py create --file post.md

# 2. Repurpose for other platforms
python3 .claude/skills/content-repurposer/scripts/repurpose.py post.md
```

## Advanced Features

### Custom Post Types

If your WordPress site has custom post types (e.g., "products", "events"):

```bash
python3 scripts/posts.py create \
  --file product.md \
  --post-type products \
  --status publish
```

### Custom Fields (ACF)

Add Advanced Custom Fields data:

```yaml
---
title: "Post Title"
custom_fields:
  field_name: "field_value"
  rating: 4.5
  price: 99
---
```

### Scheduled Publishing

Schedule posts for future publication:

```bash
python3 scripts/posts.py create \
  --file post.md \
  --status future \
  --date "2025-03-01T09:00:00"
```

### Batch Image Upload

Upload multiple images at once:

```bash
python3 scripts/media.py batch-upload \
  --directory images/product-images/ \
  --alt-prefix "Product Name"
```

## API Reference

### WordPress REST API Endpoints Used

This skill interacts with these WordPress REST API endpoints:

- `GET /wp/v2/posts` - List posts
- `POST /wp/v2/posts` - Create post
- `GET /wp/v2/posts/{id}` - Get post
- `POST /wp/v2/posts/{id}` - Update post
- `DELETE /wp/v2/posts/{id}` - Delete post
- `GET /wp/v2/media` - List media
- `POST /wp/v2/media` - Upload media
- `GET /wp/v2/categories` - List categories
- `POST /wp/v2/categories` - Create category
- `GET /wp/v2/tags` - List tags
- `POST /wp/v2/tags` - Create tag
- `GET /wp/v2/pages` - List pages
- `POST /wp/v2/pages` - Create page
- `GET /wp/v2/comments` - List comments
- `POST /wp/v2/comments` - Create comment (reply)
- `GET /wp/v2/users` - List users
- `GET /wp/v2/settings` - Get site settings

Full WordPress REST API docs: https://developer.wordpress.org/rest-api/

## Migration Notes

This skill replaces these old skills:
- `wordpress-content-preparer` (no longer needed)
- `wordpress-publishing` (merged)
- `wordpress-content-syncer` (now `sync.py`)
- `wordpress-image-metadata` (now `media.py`)

**Old workflow (4 steps, 15 minutes):**
```bash
python3 wordpress-content-preparer/scripts/prepare.py post.md
python3 wordpress-publishing/scripts/convert.py post.md
python3 wordpress-publishing/scripts/publish.py post.json
```

**New workflow (1 step, 3 minutes):**
```bash
python3 wordpress-api/scripts/posts.py create --file post.md
```

## Support

For issues:
1. Check troubleshooting section
2. Run `python3 scripts/site.py test` to verify connection
3. Use `--verbose` flag for detailed output
4. Review WordPress REST API docs
5. Check `.env` credentials

## Version

**WordPress API Skill v2.0**
- Complete WordPress REST API integration
- Not just publishing - full site management
- Posts, media, taxonomies, pages, comments, users, site operations
- Bulk operations and content sync
- Renamed from wordpress-publishing-unified
- Updated: December 2025
