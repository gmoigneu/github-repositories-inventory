import asyncio
import csv
import json
import logging
import os
import time
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import List, Optional, Dict, Any

import click
import httpx
from dotenv import load_dotenv


@dataclass
class RepositoryData:
    id: int
    name: str
    https_url: str
    description: Optional[str]
    last_commit_date: Optional[str]
    archived: bool
    contributors_count: int
    branches_count: int
    stars_count: int
    forks_count: int
    language: Optional[str]
    created_at: str
    updated_at: str


logger = logging.getLogger(__name__)

def setup_logging(debug: bool = False):
    """Setup logging configuration based on debug flag"""
    file_handler = logging.FileHandler('error.log')
    file_handler.setLevel(logging.ERROR)
    file_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(file_formatter)
    
    console_handler = logging.StreamHandler()
    if debug:
        console_handler.setLevel(logging.DEBUG)
        console_formatter = logging.Formatter('%(asctime)s - %(levelname)s - %(message)s')
    else:
        console_handler.setLevel(logging.WARNING)
        console_formatter = logging.Formatter('%(levelname)s: %(message)s')
    console_handler.setFormatter(console_formatter)
    
    logger.setLevel(logging.DEBUG)
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)


class GitHubClient:
    def __init__(self, token: str):
        self.token = token
        self.base_url = "https://api.github.com"
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github.v3+json",
            "X-GitHub-Api-Version": "2022-11-28"
        }
        self.client = httpx.AsyncClient(headers=self.headers, timeout=30.0)
        self.rate_limit_remaining = 5000
        self.rate_limit_reset = 0
    
    async def _make_request(self, url: str, params: Optional[Dict] = None, retries: int = 3) -> Optional[httpx.Response]:
        """Make HTTP request with rate limiting and retry logic"""
        for attempt in range(retries):
            try:
                # Check rate limiting
                if self.rate_limit_remaining < 10 and time.time() < self.rate_limit_reset:
                    sleep_time = self.rate_limit_reset - time.time() + 1
                    logger.warning(f"Rate limit approaching. Sleeping for {sleep_time:.1f} seconds")
                    await asyncio.sleep(sleep_time)
                
                response = await self.client.get(url, params=params)
                
                # Update rate limit info
                self.rate_limit_remaining = int(response.headers.get('x-ratelimit-remaining', 5000))
                self.rate_limit_reset = int(response.headers.get('x-ratelimit-reset', time.time() + 3600))
                
                if response.status_code == 403 and 'rate limit' in response.text.lower():
                    reset_time = int(response.headers.get('x-ratelimit-reset', time.time() + 3600))
                    sleep_time = reset_time - time.time() + 1
                    logger.warning(f"Rate limited. Sleeping for {sleep_time:.1f} seconds")
                    await asyncio.sleep(sleep_time)
                    continue
                
                response.raise_for_status()
                return response
                
            except httpx.HTTPStatusError as e:
                logger.error(f"HTTP error {e.response.status_code} for {url}: {e.response.text}")
                if attempt == retries - 1:
                    return None
                await asyncio.sleep(2 ** attempt)  # Exponential backoff
                
            except (httpx.RequestError, json.JSONDecodeError) as e:
                logger.error(f"Request error for {url}: {str(e)}")
                if attempt == retries - 1:
                    return None
                await asyncio.sleep(2 ** attempt)
                
        return None
    
    async def get_organization_repos(self, org: str) -> List[Dict[str, Any]]:
        repos = []
        page = 1
        per_page = 100
        
        while True:
            url = f"{self.base_url}/orgs/{org}/repos"
            params = {
                "page": page,
                "per_page": per_page,
                "type": "all",
                "sort": "updated",
                "direction": "desc"
            }
            
            response = await self._make_request(url, params)
            if not response:
                logger.error(f"Failed to fetch repositories page {page}")
                break
            
            try:
                page_repos = response.json()
                if not page_repos:
                    break
                    
                repos.extend(page_repos)
                
                if len(page_repos) < per_page:
                    break
                    
                page += 1
                
            except json.JSONDecodeError as e:
                logger.error(f"JSON decode error for repos page {page}: {str(e)}")
                break
            
        return repos
    
    async def get_contributors_count(self, owner: str, repo: str) -> int:
        url = f"{self.base_url}/repos/{owner}/{repo}/contributors"
        params = {"per_page": 1}
        
        response = await self._make_request(url, params)
        if not response:
            logger.debug(f"Failed to get contributors count for {owner}/{repo}")
            return 0
        
        try:
            link_header = response.headers.get("Link", "")
            if "rel=\"last\"" in link_header:
                import re
                match = re.search(r'page=(\d+)>; rel="last"', link_header)
                if match:
                    return int(match.group(1))
            
            contributors = response.json()
            return len(contributors) if contributors else 0
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error for contributors {owner}/{repo}: {str(e)}")
            return 0
    
    async def get_branches_count(self, owner: str, repo: str) -> int:
        url = f"{self.base_url}/repos/{owner}/{repo}/branches"
        params = {"per_page": 1}
        
        response = await self._make_request(url, params)
        if not response:
            logger.debug(f"Failed to get branches count for {owner}/{repo}")
            return 0
        
        try:
            link_header = response.headers.get("Link", "")
            if "rel=\"last\"" in link_header:
                import re
                match = re.search(r'page=(\d+)>; rel="last"', link_header)
                if match:
                    return int(match.group(1))
            
            branches = response.json()
            return len(branches) if branches else 0
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error for branches {owner}/{repo}: {str(e)}")
            return 0
    
    async def get_last_commit_date(self, owner: str, repo: str) -> Optional[str]:
        url = f"{self.base_url}/repos/{owner}/{repo}/commits"
        params = {"per_page": 1}
        
        response = await self._make_request(url, params)
        if not response:
            logger.debug(f"Failed to get last commit date for {owner}/{repo}")
            return None
        
        try:
            commits = response.json()
            if commits:
                return commits[0]["commit"]["committer"]["date"]
            return None
            
        except (json.JSONDecodeError, KeyError, IndexError) as e:
            logger.error(f"Error parsing commit data for {owner}/{repo}: {str(e)}")
            return None
    
    async def close(self):
        await self.client.aclose()


async def fetch_repository_data(client: GitHubClient, org: str) -> List[RepositoryData]:
    click.echo(f"Fetching repositories for organization: {org}")
    repos = await client.get_organization_repos(org)
    click.echo(f"Found {len(repos)} repositories")
    
    if not repos:
        logger.warning(f"No repositories found for organization {org}")
        return []
    
    repository_data = []
    errors = 0
    
    with click.progressbar(repos, label="Processing repositories") as bar:
        for repo in bar:
            try:
                owner = repo["owner"]["login"]
                repo_name = repo["name"]
                
                # Fetch additional data with error handling
                contributors_count = await client.get_contributors_count(owner, repo_name)
                branches_count = await client.get_branches_count(owner, repo_name)
                last_commit_date = await client.get_last_commit_date(owner, repo_name)
                
                repo_data = RepositoryData(
                    id=repo["id"],
                    name=repo["name"],
                    https_url=repo["clone_url"],
                    description=repo.get("description"),
                    last_commit_date=last_commit_date,
                    archived=repo["archived"],
                    contributors_count=contributors_count,
                    branches_count=branches_count,
                    stars_count=repo["stargazers_count"],
                    forks_count=repo["forks_count"],
                    language=repo.get("language"),
                    created_at=repo["created_at"],
                    updated_at=repo["updated_at"]
                )
                
                repository_data.append(repo_data)
                
            except (KeyError, TypeError) as e:
                errors += 1
                repo_name = repo.get("name", "unknown")
                logger.error(f"Error processing repository {repo_name}: {str(e)}")
                continue
    
    if errors > 0:
        click.echo(f"Warning: {errors} repositories had errors and were skipped. Check error.log for details.")
    
    return repository_data


def export_to_csv(data: List[RepositoryData], filename: str):
    with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
        if not data:
            return
            
        fieldnames = list(asdict(data[0]).keys())
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        
        writer.writeheader()
        for repo in data:
            writer.writerow(asdict(repo))


async def run_app(output: str):
    load_dotenv()
    
    token = os.getenv('GITHUB_API_TOKEN')
    org = os.getenv('GITHUB_ORG')
    
    if not token:
        click.echo("Error: GITHUB_API_TOKEN not found in environment variables", err=True)
        return
    
    if not org:
        click.echo("Error: GITHUB_ORG not found in environment variables", err=True)
        return
    
    client = GitHubClient(token)
    
    try:
        repository_data = await fetch_repository_data(client, org)
        
        if repository_data:
            export_to_csv(repository_data, output)
            click.echo(f"Successfully exported {len(repository_data)} repositories to {output}")
        else:
            click.echo("No repository data to export. Check error.log for details.", err=True)
        
    except httpx.HTTPStatusError as e:
        error_msg = f"HTTP error: {e.response.status_code} - {e.response.text}"
        logger.error(error_msg)
        click.echo(error_msg, err=True)
    except Exception as e:
        error_msg = f"Unexpected error: {str(e)}"
        logger.error(error_msg)
        click.echo(error_msg, err=True)
    finally:
        await client.close()


@click.command()
@click.option('--output', '-o', default='repositories.csv', help='Output CSV filename')
@click.option('--debug', is_flag=True, help='Enable debug logging')
def main(output: str, debug: bool):
    setup_logging(debug)
    asyncio.run(run_app(output))


if __name__ == "__main__":
    main()
