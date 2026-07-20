# Autonomous Agent Platform

This repository contains the backend for an autonomous software engineering platform. It is currently at **Milestone 2: Closed Loop**, which introduces user approval via Telegram and a project status dashboard.

## Project Goal

To build a robust, autonomous agent capable of executing software engineering tasks and integrating them into existing workflows, with human-in-the-loop oversight. Milestone 2 focuses on closing the feedback loop between the agent and the user.

## Architecture Overview

The system is built with a FastAPI backend, utilizing SQLAlchemy for database interactions. For Milestone 1, PostgreSQL and Docker have been substituted with SQLite and direct `subprocess` execution for rapid development and to bypass sandbox limitations. These substitutions are abstracted to allow for straightforward migration in future milestones.

### Key Components:

*   **FastAPI:** Web framework for the backend API.
*   **SQLite:** Lightweight database for persistence (will be migrated to PostgreSQL in M4).
*   **SQLAlchemy & Alembic:** ORM and database migration tool.
*   **LLMService:** Integrates with Anthropic's Claude for task planning and code generation.
*   **CodeExecutor:** Executes generated code using `subprocess.run` in a temporary directory (will be migrated to Docker in M4).
*   **GitHubClient:** Handles interactions with GitHub API (branch creation, file commits, PR creation) using a Personal Access Token.
*   **AgentWorker:** Orchestrates the planning, execution, and approval-resume phases.
*   **TelegramService:** Handles communication with the user via Telegram bot.
*   **Scheduler:** A background worker that handles approval timeouts and re-notifications.
*   **CLI Entrypoint (`run.py`):** Initiates an agent run from the terminal.

### Database Schema (SQLite):

*   **`projects`:** Stores high-level project information, status, and partial failure flags.
*   **`tasks`:** Stores individual tasks, status, and sequence.
*   **`agent_runs`:** Detailed logs of agent execution steps.
*   **`approvals`:** Tracks Telegram notification IDs and user decisions (approve/reject).

## Setup and Installation

### Prerequisites

*   Python 3.9+
*   `pip` (Python package installer)
*   `git`

### 1. Clone the Repository

```bash
git clone https://github.com/your-org/autonomous-agent-platform.git
cd autonomous-agent-platform
```

### 2. Create a Virtual Environment and Install Dependencies

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Environment Variables

Create a `.env` file in the project root based on `.env.example`:

```ini
# .env
DATABASE_URL="sqlite:///./agent_platform.db"
ANTHROPIC_API_KEY="your_anthropic_api_key"
GITHUB_TOKEN="your_github_pat"
GITHUB_REPO_OWNER="your_github_username_or_org"
LOG_LEVEL="INFO"

# Milestone 2: Telegram Integration
TELEGRAM_BOT_TOKEN="your_telegram_bot_token"
TELEGRAM_CHAT_ID="your_telegram_chat_id"
```

*   **`ANTHROPIC_API_KEY`**: Obtain this from the Anthropic console.
*   **`GITHUB_TOKEN`**: Generate a fine-grained Personal Access Token from GitHub.
*   **`TELEGRAM_BOT_TOKEN`**: Create a bot via @BotFather on Telegram.
*   **`TELEGRAM_CHAT_ID`**: Your personal Telegram chat ID (for M2 single-user).

### 4. Initialize the Database

Run Alembic migrations to set up the SQLite database schema:

```bash
alembic upgrade head
```

### 5. Start the Background Scheduler

Milestone 2 requires a background scheduler for timeout handling and re-notifications:

```bash
PYTHONPATH=. python app/worker/scheduler.py
```

## Usage

To run the autonomous agent from the command line:

```bash
python run.py --repo <your-github-repo-url> --goal "<your-agent-goal>"
```

**Example:**

```bash
python run.py --repo https://github.com/your-org/your-test-repo --goal "Add a new endpoint /hello that returns 'Hello, World!' in JSON."
```

The agent will:

1.  Create a new project entry in the database.
2.  Use the LLM to plan tasks based on the provided goal.
3.  Execute each task sequentially, generating and running code.
4.  Commit generated files to a new branch on the specified GitHub repository.
5.  Open a draft Pull Request with the changes.

## Testing

To run the unit tests for the `CodeExecutor`:

```bash
PYTHONPATH=. pytest tests/test_executor.py
```

## Deliverables

### Milestone 1: Walking Skeleton
*   SQLite DB with `projects`, `tasks`, `agent_runs` tables.
*   Planning and sequential code execution loop.
*   GitHub integration (branch, commit, draft PR).
*   CLI entrypoint (`run.py`).

### Milestone 2: Closed Loop
*   **Telegram Integration**: Bot notifications and "approve/reject" reply flow.
*   **Approval Gate**: Agent pauses for user input before final PR merge/close.
*   **Timeout Handling**: Background scheduler for 2h re-notification and 24h parking.
*   **Status Page**: Read-only web UI for tracking progress and logs.
*   **Background Tasks**: Non-blocking API for project initiation.

## Success Criteria

*   User receives a Telegram message when a project is ready for review.
*   Replying "approve" to the bot triggers a merge (simulated in M2).
*   Status page correctly displays task progress and detailed agent logs.
*   Stale projects are parked after 24 hours.

---

**Author:** Manus AI
**Date:** Jun 30, 2026
