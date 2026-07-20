import httpx
import base64
from app.core.config import settings

class GitHubClient:
    def __init__(self):
        self.token = settings.GITHUB_TOKEN
        self.owner = settings.GITHUB_REPO_OWNER
        self.base_url = "https://api.github.com"
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/vnd.github.v3+json",
        }

    def get_repo(self, repo_name: str):
        with httpx.Client() as client:
            response = client.get(
                f"{self.base_url}/repos/{self.owner}/{repo_name}",
                headers=self.headers
            )
            response.raise_for_status()
            return response.json()

    def create_branch(self, repo_name: str, branch_name: str, base_branch: str = "main"):
        with httpx.Client() as client:
            # Get the SHA of the base branch
            ref_response = client.get(
                f"{self.base_url}/repos/{self.owner}/{repo_name}/git/refs/heads/{base_branch}",
                headers=self.headers
            )
            ref_response.raise_for_status()
            sha = ref_response.json()["object"]["sha"]

            # Create the new branch
            create_response = client.post(
                f"{self.base_url}/repos/{self.owner}/{repo_name}/git/refs",
                headers=self.headers,
                json={
                    "ref": f"refs/heads/{branch_name}",
                    "sha": sha
                }
            )
            create_response.raise_for_status()
            return create_response.json()

    def create_pull_request(self, repo_name: str, title: str, head: str, base: str = "main", body: str = ""):
        with httpx.Client() as client:
            response = client.post(
                f"{self.base_url}/repos/{self.owner}/{repo_name}/pulls",
                headers=self.headers,
                json={
                    "title": title,
                    "head": head,
                    "base": base,
                    "body": body,
                    "draft": True
                }
            )
            response.raise_for_status()
            return response.json()

    def merge_pull_request(self, repo_name: str, pull_number: int):
        with httpx.Client() as client:
            url = f"{self.base_url}/repos/{self.owner}/{repo_name}/pulls/{pull_number}/merge"
            response = client.put(url, headers=self.headers)
            response.raise_for_status()
            return response.json()

    def close_pull_request(self, repo_name: str, pull_number: int):
        with httpx.Client() as client:
            url = f"{self.base_url}/repos/{self.owner}/{repo_name}/pulls/{pull_number}"
            payload = {"state": "closed"}
            response = client.patch(url, headers=self.headers, json=payload)
            response.raise_for_status()
            return response.json()

    def commit_and_push(self, repo_name: str, branch_name: str, file_path: str, content: str, commit_message: str):
        with httpx.Client() as client:
            # Get current file content (to get SHA if it exists)
            sha = None
            get_res = client.get(
                f"{self.base_url}/repos/{self.owner}/{repo_name}/contents/{file_path}?ref={branch_name}",
                headers=self.headers
            )
            # P1-4: Explicitly handle 404 vs other errors
            if get_res.status_code == 200:
                sha = get_res.json()["sha"]
            elif get_res.status_code != 404:
                get_res.raise_for_status()

            # Create or update file
            encoded_content = base64.b64encode(content.encode()).decode()
            
            payload = {
                "message": commit_message,
                "content": encoded_content,
                "branch": branch_name
            }
            if sha:
                payload["sha"] = sha

            put_res = client.put(
                f"{self.base_url}/repos/{self.owner}/{repo_name}/contents/{file_path}",
                headers=self.headers,
                json=payload
            )
            put_res.raise_for_status()
            return put_res.json()
