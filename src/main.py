"""
LinkedIn AI News Automation - FastAPI Application

Endpoints:
- POST /run - Trigger a manual run (fetch, summarize, post to LinkedIn)
- GET /runs - List last N runs (default 10)
- GET /runs/{run_id} - Get details of a specific run
- GET /stats - Get summary statistics
- GET /csv - Download the CSV file
- GET /health - Health check
"""

import os
import uuid
from datetime import datetime
from typing import Optional, List

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel

from news_fetcher import fetch_all_news
from summarizer import generate_linkedin_post
from csv_tracker import CSVTracker, RunRecord

# Try LinkedIn API, but make it optional
try:
    from linkedin_poster import post_to_linkedin
    LINKEDIN_AVAILABLE = True
except ImportError:
    LINKEDIN_AVAILABLE = False
    post_to_linkedin = None

app = FastAPI(
    title="LinkedIn AI News Automation",
    description="Automatically fetch AI news, summarize with Claude, and post to LinkedIn",
    version="1.0.0"
)

tracker = CSVTracker()


class RunRequest(BaseModel):
    days_back: int = 1
    skip_linkedin: bool = False
    force_run: bool = False


class RunResponse(BaseModel):
    run_id: str
    status: str
    news_count: int
    message: str
    linkedin_posted: bool = False


@app.get("/health")
def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "linkedin_api_available": LINKEDIN_AVAILABLE
    }


@app.post("/run", response_model=RunResponse)
def run_automation(request: RunRequest = None):
    """
    Trigger a manual run of the automation.

    - Fetches AI news from the specified number of days back
    - Summarizes using Claude
    - Posts to LinkedIn (unless skip_linkedin=True)
    - Logs to CSV
    """
    if request is None:
        request = RunRequest()

    # Check if already posted today (unless force_run)
    if not request.force_run and tracker.has_posted_today():
        return RunResponse(
            run_id="",
            status="skipped",
            news_count=0,
            message="Already posted today. Use force_run=true to override."
        )

    run_id = str(uuid.uuid4())[:8]
    timestamp = datetime.now().isoformat()

    try:
        # Step 1: Fetch news
        print(f"[{run_id}] Fetching news...")
        news_items = fetch_all_news(days_back=request.days_back)

        if not news_items:
            record = RunRecord(
                run_id=run_id,
                timestamp=timestamp,
                news_count=0,
                sources="",
                summary="No news found",
                linkedin_post="",
                status="success",
                error="No news items found for the specified date range"
            )
            tracker.add_run(record)
            return RunResponse(
                run_id=run_id,
                status="success",
                news_count=0,
                message="No news items found"
            )

        # Step 2: Generate summary and LinkedIn post
        print(f"[{run_id}] Generating LinkedIn post...")
        result = generate_linkedin_post(news_items, os.getenv('ANTHROPIC_API_KEY'))

        summary = result.get('summary', '')
        linkedin_post = result.get('linkedin_post', '')
        news_used = result.get('news_used', [])

        # Step 3: Post to LinkedIn (unless skipped)
        linkedin_posted = False
        if not request.skip_linkedin and LINKEDIN_AVAILABLE and post_to_linkedin:
            try:
                print(f"[{run_id}] Posting to LinkedIn...")
                post_to_linkedin(linkedin_post)
                linkedin_posted = True
                status = "posted"
            except Exception as e:
                print(f"[{run_id}] LinkedIn post failed: {e}")
                status = "success"  # Still success, just didn't post
                linkedin_posted = False
        else:
            status = "success"
            if request.skip_linkedin:
                status = "success (linkedin skipped)"
            elif not LINKEDIN_AVAILABLE:
                status = "success (linkedin not configured)"

        # Step 4: Log to CSV
        sources = ", ".join(set(item.source for item in news_items))
        record = RunRecord(
            run_id=run_id,
            timestamp=timestamp,
            news_count=len(news_items),
            sources=sources,
            summary=summary,
            linkedin_post=linkedin_post,
            status=status,
            error=None
        )
        tracker.add_run(record)

        print(f"[{run_id}] Done! Status: {status}")

        return RunResponse(
            run_id=run_id,
            status=status,
            news_count=len(news_items),
            message=f"Processed {len(news_items)} news items",
            linkedin_posted=linkedin_posted
        )

    except Exception as e:
        # Log failure
        record = RunRecord(
            run_id=run_id,
            timestamp=timestamp,
            news_count=0,
            sources="",
            summary="",
            linkedin_post="",
            status="failed",
            error=str(e)
        )
        tracker.add_run(record)

        raise HTTPException(status_code=500, detail=f"Run failed: {str(e)}")


@app.get("/runs")
def list_runs(limit: int = Query(default=10, ge=1, le=100)):
    """List the last N runs."""
    runs = tracker.get_all_runs(limit=limit)
    # Return simplified view (exclude full post content)
    return {
        "runs": [
            {
                "run_id": r["run_id"],
                "timestamp": r["timestamp"],
                "news_count": int(r["news_count"]),
                "sources": r["sources"],
                "status": r["status"],
                "error": r.get("error", "")
            }
            for r in runs
        ],
        "total": len(runs)
    }


@app.get("/runs/{run_id}")
def get_run(run_id: str):
    """Get details of a specific run."""
    run = tracker.get_run_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail=f"Run {run_id} not found")
    return run


@app.get("/stats")
def get_stats():
    """Get summary statistics."""
    return tracker.get_stats()


@app.get("/csv")
def download_csv():
    """Download the CSV file with all run history."""
    if not tracker.csv_path.exists():
        raise HTTPException(status_code=404, detail="No CSV file found")
    return FileResponse(
        path=str(tracker.csv_path),
        media_type="text/csv",
        filename="posted_news.csv"
    )


@app.get("/last-post")
def get_last_post():
    """Get the last LinkedIn post that was generated."""
    last_run = tracker.get_last_run()
    if not last_run:
        return {"message": "No posts yet"}
    return {
        "run_id": last_run["run_id"],
        "timestamp": last_run["timestamp"],
        "linkedin_post": last_run["linkedin_post"],
        "summary": last_run["summary"]
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
