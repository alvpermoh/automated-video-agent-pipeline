# Uploader Improvements: Scheduling & Comment Publisher

**Goal:** Update video scheduling slots to 15:00 and 03:00, and implement a robust, persistent comment publisher that ensures pinned comments are eventually posted even if initial attempts fail.

## Proposed Approach

### 1. Scheduling Logic Update
*   **Target Slots:** 03:00 (Prime LatAm) and 15:00 (Prime Spain).
*   **Implementation:** Modify `calculate_publish_time` in `src/uploader/bot.py` to use `hour=15` and `hour=3` as the search slots.
*   **Buffer:** Maintain a 15-minute safety buffer from current time.

### 2. Robust Comment Publisher
*   **Persistence:** Add `comment_status` field to entries in `data/upload_history.json`.
    *   `NOT_NEEDED`: Video has no comment metadata.
    *   `PENDING`: Comment needs to be posted.
    *   `PUBLISHED`: Comment successfully posted and pinned.
*   **Metadata Integration:** When scheduling a video, the bot will read the `pinned_comment` from metadata and save it to the history entry if present, marking it as `PENDING`.
*   **Automated Background Task:** 
    *   On startup, the bot will scan `upload_history.json` for `PENDING` comments.
    *   It will attempt to post them using the YouTube API.
    *   If successful, update history to `PUBLISHED`.
    *   If failure (e.g., 404 Video Not Found, processing), keep as `PENDING` for next attempt.
*   **Periodic Check:** Add a background thread or a simple loop in `main()` to check for pending comments every 30 minutes.

### 3. Data Flow
1.  Video detected in `aprobados`.
2.  Metadata generated (contains `pinned_comment`).
3.  Video uploaded as 'private' and scheduled for 03:00 or 15:00.
4.  Entry added to `upload_history.json` with `comment_status: "PENDING"` and the comment text.
5.  Comment publisher task picks up the entry and posts to YouTube.

## Success Criteria
*   New videos are scheduled for 03:00 or 15:00.
*   Restarting the bot triggers a check for missing comments.
*   Comment status is correctly updated in `upload_history.json`.
