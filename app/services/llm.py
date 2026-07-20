import anthropic
import json
import re
from app.core.config import settings

class LLMService:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.model = "claude-3-5-sonnet-20240620"

    def plan_tasks(self, repo_url: str, goal: str):
        prompt = f"""
        You are a senior software engineer. Your goal is to achieve the following in the repository {repo_url}:
        Goal: {goal}
        
        Break this goal down into a flat list of sequential tasks. 
        Each task should be clear and actionable.
        Return the result as a JSON list of objects with 'title' and 'description' fields.
        """
        
        message = self.client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        # Extract JSON from response (simple parsing for M1)
        content = message.content[0].text
        try:
            # Look for JSON block
            start = content.find("[")
            end = content.rfind("]") + 1
            tasks = json.loads(content[start:end])
            return tasks
        except Exception as e:
            print(f"Error parsing LLM response: {e}")
            return []

    def execute_task(self, task_description: str, context: dict):
        prompt = f"""
        You are an autonomous agent executing a software engineering task.
        Task: {task_description}
        Context: {json.dumps(context)}
        
        Provide the code necessary to complete this task. 
        Return only the code block that can be executed.
        """
        
        message = self.client.messages.create(
            model=self.model,
            max_tokens=2048,
            messages=[
                {"role": "user", "content": prompt}
            ]
        )
        
        code = message.content[0].text
        # P1-1: Strip markdown code fences if present
        code = re.sub(r'^```python\n', '', code, flags=re.MULTILINE)
        code = re.sub(r'^```\n?', '', code, flags=re.MULTILINE)
        code = code.strip('`').strip()
        
        return code
