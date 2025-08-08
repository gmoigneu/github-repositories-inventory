# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

A complete Python application that fetches comprehensive GitHub repository information for a specific organization and exports it to CSV format for Google Sheets import. The app collects detailed repository metadata including basic info, activity metrics, and statistics.

## Project Structure

- `main.py` - Complete implementation with async GitHub API client, data collection, and CSV export
- `pyproject.toml` - UV project configuration with Python 3.13+ and required dependencies
- `.env` - Environment variables for GitHub token and organization (not in git)
- `README.md` - User documentation and setup instructions

## Development Commands

### Environment Setup
```bash
# Install dependencies
uv sync

# Run the application
uv run main.py

# Run with custom output
uv run main.py --output custom_name.csv

# Install new dependencies
uv add <package-name>
```

### Code Quality
```bash
# Format code
uv run ruff format

# Lint code
uv run ruff check

# Type checking (if mypy is added)
uv run mypy main.py
```

## Implementation Architecture

### Core Components

1. **RepositoryData** (`main.py:14-27`) - Dataclass defining repository structure with 13 fields
2. **GitHubClient** (`main.py:30-128`) - Async HTTP client for GitHub API with methods:
   - `get_organization_repos()` - Fetch all org repos with pagination
   - `get_contributors_count()` - Count contributors using Link headers
   - `get_branches_count()` - Count branches using Link headers  
   - `get_last_commit_date()` - Get most recent commit timestamp
3. **fetch_repository_data()** (`main.py:131-166`) - Main data collection with progress tracking
4. **export_to_csv()** (`main.py:169-179`) - CSV export using dataclass fields
5. **CLI interface** (`main.py:182-214`) - Click-based command with error handling

### Key Features

- **Async operations** for efficient API calls
- **Pagination handling** for large organizations
- **Link header parsing** for accurate counts without fetching all data
- **Progress tracking** with click progress bar
- **Comprehensive error handling** for API failures
- **Graceful degradation** when individual repo data fails

### Environment Variables

Required in `.env` file:
- `GITHUB_API_TOKEN` - GitHub personal access token
- `GITHUB_ORG` - Target organization name

### Data Fields Collected

Complete repository metadata including: id, name, https_url, description, last_commit_date, archived, contributors_count, branches_count, stars_count, forks_count, language, created_at, updated_at.

### GitHub API Usage

- Uses GitHub REST API v3 with proper headers
- Handles rate limiting through error handling
- Optimized requests using Link headers for counts
- Proper authentication with Bearer tokens