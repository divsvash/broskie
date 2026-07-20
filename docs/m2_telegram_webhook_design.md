# Telegram Webhook Handler Design (Milestone 2)

## Overview
The Telegram webhook handler is the entry point for user decisions (approval/rejection). It must be robust, idempotent, and handle edge cases gracefully.

## Webhook Endpoint
`POST /api/v1/telegram/webhook`

## Logic Flow

1.  **Parse Inbound Message:**
    *   Extract `chat_id`, `text`, and `message_id`.
    *   Identify the project associated with the `chat_id` (using `external_msg_id` from the `approvals` table).

2.  **Idempotency & State Guard:**
    *   **Fetch Project:** Get the project from the database.
    *   **Check Status:** 
        ```python
        if project.status != "awaiting_approval":
            # Event is stale or already processed (retry from Telegram)
            return JSONResponse(content={"status": "ignored", "reason": "already_processed"}, status_code=200)
        ```
    *   This ensures that retried webhooks or racing decisions are discarded.

3.  **Process Decision:**
    *   **If "approve":**
        *   Update `project.status = "approved"`.
        *   Record approval in the `approvals` table (`decided_at`, `decision`).
        *   **Direct Trigger:** Trigger `resume_project(project.id, "approve")` immediately using FastAPI's `BackgroundTasks`. No polling.
    *   **If "reject":**
        *   Update `project.status = "rejected"`.
        *   Record rejection in the `approvals` table (`decided_at`, `decision`).
        *   **Direct Trigger:** Trigger `resume_project(project.id, "reject")` immediately using FastAPI's `BackgroundTasks`. No polling.
    *   **Else:**
        *   Send a "help" message back to the user via Telegram.

4.  **Response:**
    *   Always return `200 OK` to Telegram immediately after enqueuing the background task.

## Schema Additions

### `approvals` table
*   `id`: UUID
*   `project_id`: UUID (FK)
*   `channel`: String (e.g., "telegram")
*   `external_msg_id`: String (Telegram message ID for the notification sent to user)
*   `decision`: String ("approve", "reject", NULL)
*   `created_at`: DateTime
*   `decided_at`: DateTime (NULL until user responds)

### `projects` table updates
*   `status`: Add "awaiting_approval", "approved", "rejected", "timed_out", "parked".
*   `has_partial_failure`: Boolean (Default: False). Set to `True` if any task failed but at least one succeeded. This allows querying for partial failures without parsing message text.

## Error Handling
*   If `resume_project` fails (e.g., GitHub API error), the background task will update the project status to `failed` and log the error in the `agent_runs` table.
*   User is notified of the failure via Telegram.
