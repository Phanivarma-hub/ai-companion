import urllib.request
import json

url = 'https://api.github.com/users/Phanivarma-hub/repos?per_page=100&sort=updated'
req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
try:
    with urllib.request.urlopen(req) as r:
        repos = json.loads(r.read().decode())
    print(f"Total GitHub Repos: {len(repos)}")
    for repo in repos:
        name = repo.get("name")
        lang = repo.get("language") or "Unknown"
        desc = repo.get("description") or "No description"
        stars = repo.get("stargazers_count", 0)
        topics = repo.get("topics", [])
        print(f"• {name} | {lang} | {desc} | Topics: {topics}")
except Exception as e:
    print(f"Error querying GitHub API: {e}")
