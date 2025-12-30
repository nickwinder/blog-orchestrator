# Blog Orchestrator - Claude Code Plugin Marketplace

A comprehensive Claude Code plugin marketplace for blog management and automation workflows.

## Overview

The **blog-orchestrator** marketplace provides specialized plugins for managing blog content creation, publishing, scheduling, analytics, and multi-platform orchestration. Each plugin is designed to streamline specific aspects of blog management workflows.

## Installation

### Adding the Marketplace

Add this marketplace to your Claude Code environment:

```bash
# From GitHub (once published)
/plugin marketplace add nickwinder/blog-orchestrator
```

### Installing Plugins

Browse available plugins interactively:
```bash
/plugin
```

Or install directly:
```bash
/plugin install <plugin-name>@blog-orchestrator
```

## Available Plugins

Currently, this marketplace is ready for plugins. Add your first plugin following the guide below.

## Adding New Plugins to This Marketplace

### Quick Start

1. **Create plugin directory structure:**
```bash
mkdir -p plugins/your-plugin-name/{.claude-plugin,commands,agents,skills,hooks,scripts}
```

2. **Create plugin manifest** (`plugins/your-plugin-name/.claude-plugin/plugin.json`):
```json
{
  "name": "your-plugin-name",
  "description": "Brief description of what this plugin does",
  "version": "1.0.0",
  "author": {
    "name": "Your Name",
    "email": "your@email.com"
  },
  "keywords": ["blog", "automation", "relevant-tags"]
}
```

3. **Register plugin in marketplace** (`.claude-plugin/marketplace.json`):
```json
{
  "plugins": [
    {
      "name": "your-plugin-name",
      "source": "your-plugin-name",
      "description": "Brief description",
      "version": "1.0.0",
      "author": {
        "name": "Your Name"
      },
      "category": "publishing|scheduling|analytics|content|automation",
      "tags": ["blog", "relevant", "tags"]
    }
  ]
}
```

4. **Add plugin components:**
   - **Commands**: Create `.md` files in `commands/` directory
   - **Agents**: Create `.md` files in `agents/` directory
   - **Skills**: Create `SKILL.md` files in `skills/<skill-name>/` subdirectories
   - **Hooks**: Create `hooks.json` for lifecycle automation
   - **Scripts**: Add supporting scripts in `scripts/` directory

### Plugin Directory Structure

```
plugins/your-plugin-name/
├── .claude-plugin/
│   └── plugin.json           # Required: Plugin manifest
├── commands/                 # Optional: Slash commands
│   ├── publish.md
│   └── preview.md
├── agents/                   # Optional: Specialized agents
│   └── content-optimizer.md
├── skills/                   # Optional: Complex workflows
│   └── seo-analysis/
│       └── SKILL.md
├── hooks/                    # Optional: Lifecycle hooks
│   └── hooks.json
├── scripts/                  # Optional: Supporting scripts
│   ├── wordpress-api.py
│   └── analytics.js
└── README.md                 # Optional: Plugin documentation
```

### Plugin Categories

Use these categories when registering plugins:

- **publishing**: Publishing and deployment workflows
- **scheduling**: Content calendar and scheduling
- **analytics**: Performance tracking and metrics
- **content**: Content creation and optimization
- **automation**: Workflow automation and integration

### Testing Your Plugin

1. **Add marketplace locally:**
```bash
/plugin marketplace add <repo_location>
```

2. **Install your plugin:**
```bash
/plugin install your-plugin-name@blog-orchestrator
```

3. **Test commands:**
```bash
/your-command-name
```

4. **Validate:**
```bash
/plugin validate <repo_location>
```

## Plugin Development Best Practices

### Naming Conventions

- **Plugin names**: Use kebab-case (e.g., `blog-publisher`, `content-scheduler`)
- **Commands**: Use verb-noun format (e.g., `publish-post`, `schedule-content`)
- **Agents**: Use role-based names (e.g., `content-optimizer`, `seo-specialist`)

### Configuration

- Use `${CLAUDE_PLUGIN_ROOT}` for paths in hooks and MCP server configs
- Store environment variables in user's `.env`, not in plugin files
- Provide clear setup instructions in plugin README.md

### Documentation

Each plugin should include:
- Clear description of functionality
- Setup/installation requirements
- Usage examples
- Environment variable documentation
- API key requirements (if any)

## Example Plugins for Blog Management

Here are plugin ideas for this marketplace:

1. **blog-publisher**: Publish posts to WordPress, Medium, Ghost
2. **content-scheduler**: Manage editorial calendar and publication dates
3. **seo-optimizer**: Analyze content for SEO best practices
4. **analytics-tracker**: Track blog performance metrics
5. **image-processor**: Optimize and manage blog images
6. **social-media-sync**: Cross-post to social platforms
7. **draft-manager**: Organize and track blog drafts
8. **link-checker**: Validate internal and external links

## Publishing to GitHub

When ready to share your marketplace:

1. **Initialize Git repository:**
```bash
cd <repo_location>
git init
git add .
git commit -m "Initial marketplace setup"
```

2. **Create GitHub repository** and push:
```bash
git remote add origin https://github.com/your-org/blog-orchestrator.git
git push -u origin main
```

3. **Users can then add your marketplace:**
```bash
/plugin marketplace add your-org/blog-orchestrator
```

## Support

For issues, questions, or contributions:
- Open an issue on GitHub
- Submit pull requests for new plugins
- Contact: nicholastwinder@gmail.com

## License

MIT License - See LICENSE file for details

## Version

Current marketplace version: 1.0.0
