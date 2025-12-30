# Plugin Creation Guide for Blog Orchestrator

This guide walks you through creating a new plugin for the blog-orchestrator marketplace.

## Quick Start

### 1. Copy the Template

```bash
cd <repo_location>
cp -r docs/templates/plugin-template plugins/your-plugin-name
```

### 2. Update Plugin Manifest

Edit `plugins/your-plugin-name/.claude-plugin/plugin.json`:

```json
{
  "name": "your-plugin-name",
  "description": "What your plugin does",
  "version": "1.0.0",
  "author": {
    "name": "Your Name",
    "email": "your@email.com"
  },
  "keywords": ["blog", "relevant", "tags"]
}
```

### 3. Register in Marketplace

Edit `.claude-plugin/marketplace.json` and add to the `plugins` array:

```json
{
  "name": "your-plugin-name",
  "source": "your-plugin-name",
  "description": "Brief description",
  "version": "1.0.0",
  "author": {
    "name": "Your Name"
  },
  "category": "publishing",
  "tags": ["blog", "automation"]
}
```

### 4. Customize Components

Replace the template files with your actual implementation:

- **Commands**: Edit/create `.md` files in `commands/`
- **Agents**: Edit/create `.md` files in `agents/`
- **Skills**: Edit/create `SKILL.md` in `skills/<skill-name>/`
- **Hooks**: Configure `hooks/hooks.json` if needed
- **Scripts**: Add supporting scripts to `scripts/`

### 5. Test Locally

```bash
# Add marketplace
/plugin marketplace add <repo_location>

# Install your plugin
/plugin install your-plugin-name@blog-orchestrator

# Test commands
/your-command-name
```

## Plugin Components in Detail

### Commands

Commands are slash commands that users can invoke directly.

**Location**: `commands/*.md`

**Example**: `commands/publish-post.md`

```markdown
# Publish Post

Publish a blog post to the configured platform with proper formatting and metadata.

## Workflow

1. Validate post content and metadata
2. Format for target platform
3. Upload images and assets
4. Publish to platform
5. Verify publication

## Required Information

- Post title
- Post content
- Target platform (WordPress, Medium, etc.)
- Publication status (draft/published)

## Example

`/publish-post`
```

**Best Practices**:
- Use imperative verb-noun format: `publish-post`, `schedule-content`
- Keep focused on one task
- Document required inputs clearly
- Provide usage examples

### Agents

Agents are specialized AI assistants with domain expertise.

**Location**: `agents/*.md`

**Example**: `agents/seo-optimizer.md`

```markdown
---
name: seo-optimizer
description: SEO specialist for optimizing blog content for search engines
model: sonnet
---

# SEO Optimization Agent

You are an expert SEO specialist focusing on blog content optimization.

## Expertise

- On-page SEO best practices
- Keyword research and optimization
- Content structure and readability
- Meta tags and descriptions
- Internal linking strategies

## Responsibilities

When invoked, you should:
1. Analyze blog post content for SEO opportunities
2. Suggest keyword placement and density improvements
3. Recommend meta title and description
4. Identify internal linking opportunities
5. Check readability and structure

## Output Format

Provide:
1. **SEO Score**: Overall assessment (0-100)
2. **Issues Found**: List of problems with severity
3. **Recommendations**: Specific, actionable improvements
4. **Optimized Meta Tags**: Suggested title and description
```

**Best Practices**:
- Use descriptive names reflecting role
- Specify model in frontmatter (sonnet/opus/haiku)
- Define clear expertise areas
- Document expected output format

### Skills

Skills are complex, multi-step workflows.

**Location**: `skills/<skill-name>/SKILL.md`

**Example**: `skills/content-calendar/SKILL.md`

```markdown
---
name: content-calendar
description: This skill should be used when planning and managing blog content publication schedules. Provides calendar creation, scheduling, and tracking.
---

# Content Calendar Management

## Overview

This skill helps manage your blog's editorial calendar, scheduling posts, tracking drafts, and coordinating publication dates.

## When to Use This Skill

Use this skill when you need to:
- Plan upcoming blog posts
- Schedule publication dates
- Track draft status
- Coordinate multi-author calendars
- Generate editorial calendars

## Workflow

### Step 1: Gather Calendar Data
- Read existing drafts
- Collect publication dates
- Identify gaps in schedule

### Step 2: Create Calendar
- Generate calendar view (weekly/monthly)
- Assign posts to dates
- Highlight important deadlines

### Step 3: Export & Share
- Format as table or CSV
- Include post status
- Add author assignments

## Required Information

- Date range for calendar
- Draft location/directory
- Preferred calendar format

## Expected Output

- Visual calendar representation
- List of scheduled posts
- Gaps and recommendations
```

**Best Practices**:
- Include YAML frontmatter with name and description
- Start description with "This skill should be used when..."
- Break into clear workflow steps
- Document inputs and outputs

### Hooks

Hooks allow you to run automation before/after tool calls.

**Location**: `hooks/hooks.json`

**Example**: `hooks/hooks.json`

```json
{
  "preToolCall": {
    "Bash": {
      "command": "${CLAUDE_PLUGIN_ROOT}/scripts/pre-publish-check.sh"
    }
  },
  "postToolCall": {
    "Write": {
      "command": "echo 'File written at: $(date)' >> ${CLAUDE_PLUGIN_ROOT}/logs/activity.log"
    }
  }
}
```

**Available Hooks**:
- `preToolCall`: Before tool execution
- `postToolCall`: After tool execution
- `prePromptSubmit`: Before prompt submission
- `postPromptSubmit`: After prompt submission

**Best Practices**:
- Use `${CLAUDE_PLUGIN_ROOT}` for plugin paths
- Keep hook scripts lightweight
- Log to plugin's logs/ directory
- Handle errors gracefully

### Scripts

Supporting scripts for your plugin functionality.

**Location**: `scripts/*`

**Example**: `scripts/wordpress-publish.py`

```python
#!/usr/bin/env python3
"""
Publish blog post to WordPress via REST API
"""
import os
import sys
import requests
from typing import Dict, Any

def publish_post(title: str, content: str, status: str = "draft") -> Dict[str, Any]:
    """Publish post to WordPress"""
    wp_url = os.getenv("WORDPRESS_URL")
    wp_user = os.getenv("WORDPRESS_USER")
    wp_token = os.getenv("WORDPRESS_APP_TOKEN")

    if not all([wp_url, wp_user, wp_token]):
        raise ValueError("Missing WordPress credentials")

    endpoint = f"{wp_url}/wp-json/wp/v2/posts"

    response = requests.post(
        endpoint,
        auth=(wp_user, wp_token),
        json={
            "title": title,
            "content": content,
            "status": status
        }
    )

    response.raise_for_status()
    return response.json()

if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: wordpress-publish.py <title> <content> [status]")
        sys.exit(1)

    title = sys.argv[1]
    content = sys.argv[2]
    status = sys.argv[3] if len(sys.argv) > 3 else "draft"

    result = publish_post(title, content, status)
    print(f"Published: {result['link']}")
```

**Best Practices**:
- Make scripts executable: `chmod +x scripts/*.py`
- Use environment variables for config
- Provide clear error messages
- Include usage documentation
- Support common platforms (Python, Node.js, Bash)

## Categories

Choose the most appropriate category when registering your plugin:

- **publishing**: Deploying content to blogs/platforms
- **scheduling**: Content calendar and timing
- **analytics**: Performance metrics and tracking
- **content**: Content creation and optimization
- **automation**: Workflow automation and integration

## Environment Variables

Document all required environment variables in your plugin's README:

```markdown
## Configuration

### Required Environment Variables

```bash
# WordPress credentials
WORDPRESS_URL=https://yourblog.com
WORDPRESS_USER=admin
WORDPRESS_APP_TOKEN=your-token-here

# Optional
ANALYTICS_KEY=your-key
```

Add to `.env` in your project root.
```

## Testing Checklist

Before publishing your plugin:

- [ ] Plugin manifest (plugin.json) is valid JSON
- [ ] Marketplace registration includes all required fields
- [ ] Commands have clear descriptions and examples
- [ ] Agents have proper YAML frontmatter
- [ ] Skills include "when to use" guidance
- [ ] Scripts are executable and tested
- [ ] README documents all features
- [ ] Environment variables are documented
- [ ] Test installation locally
- [ ] Validate with `/plugin validate`

## Publishing Your Plugin

### 1. Test Locally

```bash
/plugin marketplace add <repo_location>
/plugin install your-plugin-name@blog-orchestrator
```

### 2. Update Marketplace Version

Edit `.claude-plugin/marketplace.json`:

```json
{
  "metadata": {
    "version": "1.1.0"  // Increment version
  }
}
```

### 3. Commit and Push

```bash
git add .
git commit -m "Add your-plugin-name plugin"
git push origin main
```

### 4. Users Update Marketplace

```bash
/plugin marketplace update blog-orchestrator
/plugin install your-plugin-name@blog-orchestrator
```

## Examples from Common Blog Plugins

### Example 1: Simple Publishing Plugin

**Structure**:
```
plugins/blog-publisher/
├── .claude-plugin/plugin.json
├── commands/
│   └── publish.md
└── scripts/
    └── wordpress-api.py
```

**Use case**: Quick publishing without complex workflows

### Example 2: Complex SEO Plugin

**Structure**:
```
plugins/seo-suite/
├── .claude-plugin/plugin.json
├── commands/
│   ├── analyze.md
│   └── optimize.md
├── agents/
│   └── seo-specialist.md
├── skills/
│   ├── keyword-research/SKILL.md
│   └── content-audit/SKILL.md
└── scripts/
    ├── keyword-analyzer.py
    └── serp-checker.py
```

**Use case**: Comprehensive SEO workflow with multiple tools

### Example 3: Automation Plugin

**Structure**:
```
plugins/content-automator/
├── .claude-plugin/plugin.json
├── hooks/
│   └── hooks.json
└── scripts/
    ├── schedule-post.sh
    └── auto-publish.py
```

**Use case**: Background automation with minimal user interaction

## Getting Help

- Check existing plugins in the marketplace for examples
- Review the main README.md for marketplace guidelines
- Test incrementally as you build
- Validate frequently with `/plugin validate`

## Next Steps

1. Copy the template
2. Customize for your use case
3. Test locally
4. Register in marketplace
5. Commit and share
