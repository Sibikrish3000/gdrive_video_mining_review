# High-Speed Google Drive Video Review Tool

This application provides a fast, local web interface for reviewing and categorizing video clips stored in a Google Drive folder. It uses an intelligent pre-caching system to ensure near-instant playback between videos.

## Prerequisites

You need **one** of the following installed on your system:

1.  **`uv` (Recommended):** A super-fast Python package installer. This is the easiest way to get started. [Installation instructions](https://github.com/astral-sh/uv).
2.  **Python 3.8+:** A standard Python installation. You will need to install packages manually if you use this option.

## One-Time Setup

1.  **Google Credentials:**
    *   Follow the Google Cloud instructions to create an **OAuth 2.0 Client ID** for a **Desktop app**.
    *   Download the JSON file and rename it to `credentials.json` in this folder.

2.  **Configure Folders:**
    *   Create a new file named `.env` in this folder.
    *   Open it and add the IDs of your Google Drive folders:
        ```
        PENDING_REVIEW_FOLDER_ID="ID_OF_FOLDER_WITH_NEW_CLIPS"
        FINAL_APPROVED_FOLDER_ID="ID_OF_FOLDER_FOR_GOOD_CLIPS"
        ```

## How to Run

Simply run the start script for your operating system:

*   **On Windows:** Double-click `start.bat`.
*   **On macOS or Linux:** Open a terminal in this folder and run `./start.sh`.
### For Production / Standard Use:

1.  Build and run the container in the background:
    ```bash
    docker compose up --build -d
    ```
    *   The `-d` flag runs it in "detached" mode.
2.  Open **http://localhost:5000** in your web browser to start reviewing.
3.  To stop the application, run: `docker compose down`.

### For Active Development:

1.  Run the container with `watch` mode enabled:
    ```bash
    docker compose watch
    ```
The first time you run the app, it will:
*   (If using `uv`) Automatically create a local Python environment and install all dependencies.
*   Open a browser window for you to log in to your Google Account and grant permission. This creates a `token.json` file so you don't have to log in again.

After that, just open **http://127.0.0.1:5000** in your web browser to start reviewing!