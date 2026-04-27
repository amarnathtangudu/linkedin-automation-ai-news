"""
CSV tracker for logging posted news to prevent duplicates and track history.
"""

import csv
import os
from datetime import datetime
from typing import List, Dict, Optional
from dataclasses import dataclass, asdict
from pathlib import Path


@dataclass
class RunRecord:
    run_id: str
    timestamp: str
    news_count: int
    sources: str
    summary: str
    linkedin_post: str
    status: str  # 'success', 'failed', 'posted'
    error: Optional[str] = None


class CSVTracker:
    def __init__(self, csv_path: str = "posted_news.csv"):
        self.csv_path = Path(csv_path)
        self._ensure_file_exists()

    def _ensure_file_exists(self):
        """Create CSV file with headers if it doesn't exist."""
        if not self.csv_path.exists():
            self.csv_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.csv_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'run_id', 'timestamp', 'news_count', 'sources',
                    'summary', 'linkedin_post', 'status', 'error'
                ])

    def add_run(self, record: RunRecord):
        """Add a new run record to the CSV."""
        with open(self.csv_path, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                record.run_id,
                record.timestamp,
                record.news_count,
                record.sources,
                record.summary,
                record.linkedin_post,
                record.status,
                record.error or ''
            ])

    def get_all_runs(self, limit: int = 100) -> List[Dict]:
        """Get all runs, optionally limited to most recent."""
        runs = []
        with open(self.csv_path, 'r', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                runs.append(row)

        # Return most recent first, limited
        return list(reversed(runs))[-limit:]

    def get_run_by_id(self, run_id: str) -> Optional[Dict]:
        """Get a specific run by ID."""
        for run in self.get_all_runs(limit=None):
            if run['run_id'] == run_id:
                return run
        return None

    def get_last_run(self) -> Optional[Dict]:
        """Get the most recent run."""
        runs = self.get_all_runs(limit=1)
        return runs[0] if runs else None

    def has_posted_today(self) -> bool:
        """Check if a post was already made today."""
        today = datetime.now().strftime('%Y-%m-%d')
        for run in self.get_all_runs(limit=10):
            if run['timestamp'].startswith(today):
                return True
        return False

    def get_stats(self) -> Dict:
        """Get summary statistics."""
        runs = self.get_all_runs(limit=None)
        return {
            'total_runs': len(runs),
            'successful': sum(1 for r in runs if r['status'] == 'success'),
            'failed': sum(1 for r in runs if r['status'] == 'failed'),
            'total_posts': sum(1 for r in runs if r['status'] == 'posted'),
            'last_run': runs[0]['timestamp'] if runs else None
        }


if __name__ == "__main__":
    tracker = CSVTracker()
    print(f"CSV file: {tracker.csv_path}")
    print(f"Stats: {tracker.get_stats()}")
