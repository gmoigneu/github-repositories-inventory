# Git Inventory

A Python tool to fetch comprehensive GitHub repository information for an organization and export it to CSV format for Google Sheets import.

## Features

- Fetches all repositories from a GitHub organization
- Collects comprehensive repository data including:
  - Basic info: ID, name, HTTPS URL, description
  - Activity: last commit date, created/updated timestamps
  - Statistics: stars, forks, contributors count, branches count
  - Status: archived status, primary language
- Exports data to CSV format optimized for Google Sheets
- Handles GitHub API pagination and rate limiting
- Progress tracking during data collection

## Setup

1. **Install dependencies:**
   ```bash
   uv sync
   ```

2. **Create environment file:**
   Create a `.env` file with your GitHub credentials:
   ```
   GITHUB_API_TOKEN=your_github_token_here
   GITHUB_ORG=organization_name
   ```

   To create a GitHub token:
   - Go to GitHub ’ Settings ’ Developer settings ’ Personal access tokens
   - Generate a new token with `repo` and `read:org` permissions

## Usage

**Basic usage:**
```bash
uv run main.py
```

**Custom output filename:**
```bash
uv run main.py --output my_repos.csv
```

**Help:**
```bash
uv run main.py --help
```

## Output

The tool generates a CSV file with the following columns:
- `id` - Repository ID
- `name` - Repository name
- `https_url` - Clone URL (HTTPS)
- `description` - Repository description
- `last_commit_date` - Date of most recent commit
- `archived` - Whether repository is archived
- `contributors_count` - Number of contributors
- `branches_count` - Number of branches
- `stars_count` - Number of stars
- `forks_count` - Number of forks
- `language` - Primary programming language
- `created_at` - Repository creation date
- `updated_at` - Last update date

## Requirements

- Python 3.13+
- GitHub API token with appropriate permissions
- Internet connection for API access

## Error Handling

- Graceful handling of API rate limits
- Continues processing if individual repository data fails
- Clear error messages for authentication and network issues