"""
Chunked Gaia DR3 data downloader with async queries and RA-based splitting.

This module provides a high-level API for downloading large datasets from Gaia DR3
with automatic query chunking, progress tracking, and batched CSV output.
"""

import os
import csv
import time
import traceback
from pathlib import Path
from typing import Optional, List, Dict, Any
from dataclasses import dataclass
from datetime import datetime

import requests
from astroquery.gaia import Gaia
from astropy.table import Table, vstack
from dotenv import load_dotenv


@dataclass
class DownloadConfig:
    """Configuration for Gaia download operations."""

    ra_slices: int = 360
    output_dir: str = "data/gaia"
    batch_size: int = 10000
    poll_interval: float = 5.0
    max_retries: int = 3
    retry_delay: float = 10.0
    output_format: str = "csv"


class GaiaDownloader:
    """
    High-level API for chunked Gaia DR3 data downloads.

    Features:
    - Automatic authentication from .env file
    - Async query execution
    - Query splitting by RA (right ascension)
    - Progress tracking
    - Batched CSV output
    - Error handling and retries

    Example:
        >>> downloader = GaiaDownloader()
        >>> query = '''
        ...     SELECT source_id, ra, dec, parallax, pmra, pmdec
        ...     FROM gaiadr3.gaia_source
        ...     WHERE parallax > 1
        ... '''
        >>> downloader.download_chunked(query, ra_slices=360)
    """

    def __init__(
        self, env_file: Optional[str] = None, config: Optional[DownloadConfig] = None
    ):
        """
        Initialize the Gaia downloader.

        Args:
            env_file: Path to .env file with credentials. Defaults to .env in project root.
            config: Download configuration. Uses defaults if not provided.
        """
        self.config = config or DownloadConfig()
        self._load_credentials(env_file)
        self._init_gaia()

    def _load_credentials(self, env_file: Optional[str] = None):
        """Load Gaia credentials from .env file."""
        if env_file:
            load_dotenv(env_file)
        else:
            load_dotenv()

        self.username = os.getenv("GAIA_USERNAME")
        self.password = os.getenv("GAIA_PASSWORD")

        if not self.username or not self.password:
            raise ValueError(
                "GAIA_USERNAME and GAIA_PASSWORD must be set in .env file.\n"
                "Create a .env file with:\n"
                "GAIA_USERNAME=your_username\n"
                "GAIA_PASSWORD=your_password"
            )

    def _init_gaia(self):
        """Initialize and authenticate with Gaia TAP+ service."""
        try:
            Gaia.login(user=self.username, password=self.password)
            print(f"✓ Successfully authenticated with Gaia as {self.username}")
        except Exception as e:
            raise RuntimeError(f"Failed to authenticate with Gaia: {e}")

    def download_chunked(
        self,
        query: str,
        ra_slices: Optional[int] = None,
        output_name: Optional[str] = None,
        progress_callback: Optional[callable] = None,
        ra_column: str = "ra",
    ) -> Path:
        """
        Download Gaia data with automatic RA-based chunking.

        Args:
            query: ADQL query string. Should NOT include WHERE clause for RA filtering.
            ra_slices: Number of RA slices (default from config).
            output_name: Output filename without extension. Auto-generated if not provided.
            progress_callback: Optional callback function(slice_num, total_slices, rows_downloaded).
            ra_column: Qualified RA column for filtering (e.g. "g.ra" when using FROM ... AS g).

        Returns:
            Path to the output CSV file.
        """
        ra_slices = ra_slices or self.config.ra_slices

        if output_name is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_name = f"gaia_dr3_{timestamp}"

        output_dir = Path(self.config.output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)
        output_file = output_dir / f"{output_name}.{self.config.output_format}"

        print(f"\n{'='*70}")
        print(f"Starting chunked Gaia DR3 download")
        print(f"{'='*70}")
        print(f"RA slices: {ra_slices}")
        print(f"Output: {output_file}")
        print(f"{'='*70}\n")

        # Calculate RA slice boundaries
        ra_min = 0.0
        ra_max = 360.0
        ra_step = (ra_max - ra_min) / ra_slices

        total_rows = 0
        first_chunk = True

        for i in range(ra_slices):
            ra_start = ra_min + i * ra_step
            ra_end = ra_start + ra_step

            print(
                f"\n[Slice {i+1}/{ra_slices}] RA range: {ra_start:.2f}° - {ra_end:.2f}°"
            )

            # Modify query to include RA filter
            chunked_query = self._add_ra_filter(query, ra_start, ra_end, ra_column)

            # Execute query with retries
            table = self._execute_query_with_retry(chunked_query, i + 1, ra_slices)

            if table is None or len(table) == 0:
                print(f"  → No data returned for this slice")
                continue

            rows_in_slice = len(table)
            total_rows += rows_in_slice
            print(f"  ✓ Retrieved {rows_in_slice:,} rows")

            # Write to CSV in batches
            self._write_csv_batch(table, output_file, first_chunk)
            first_chunk = False

            if progress_callback:
                progress_callback(i + 1, ra_slices, total_rows)

            print(f"  ✓ Written to {output_file}")
            print(f"  → Total rows so far: {total_rows:,}")

        print(f"\n{'='*70}")
        print(f"Download complete!")
        print(f"Total rows: {total_rows:,}")
        print(f"Output file: {output_file}")
        print(f"{'='*70}\n")

        return output_file

    def _add_ra_filter(
        self, query: str, ra_start: float, ra_end: float, ra_column: str = "ra"
    ) -> str:
        """Add RA filter to the query."""
        query = query.strip()

        # Check if query already has a WHERE clause
        if "WHERE" in query.upper():
            # Add RA filter to existing WHERE clause (use qualified column for JOINs)
            ra_filter = f"({ra_column} >= {ra_start} AND {ra_column} < {ra_end})"
            # Find WHERE position and add our filter
            where_pos = query.upper().find("WHERE")
            before_where = query[: where_pos + 5]  # Include "WHERE"
            after_where = query[where_pos + 5 :]
            filtered_query = f"{before_where} {ra_filter} AND ({after_where.strip()})"
        else:
            # Add WHERE clause with RA filter
            ra_filter = f"WHERE ra >= {ra_start} AND ra < {ra_end}"
            # Insert before ORDER BY, LIMIT, or at the end
            for keyword in ["ORDER BY", "LIMIT"]:
                if keyword in query.upper():
                    pos = query.upper().find(keyword)
                    filtered_query = f"{query[:pos].strip()} {ra_filter} {query[pos:]}"
                    break
            else:
                filtered_query = f"{query} {ra_filter}"

        return filtered_query

    def _execute_query_with_retry(
        self, query: str, slice_num: int, total_slices: int
    ) -> Optional[Table]:
        """Execute async query with retry logic. Falls back to sync on 500 errors."""
        for attempt in range(self.config.max_retries):
            try:
                print(
                    f"  → Submitting async query (attempt {attempt+1}/{self.config.max_retries})..."
                )

                # Launch async job
                job = Gaia.launch_job_async(query)

                # Poll for completion
                print(f"  → Job submitted. Polling for completion...")
                start_time = time.time()

                while True:
                    phase = job.get_phase()

                    if phase == "COMPLETED":
                        elapsed = time.time() - start_time
                        print(f"  ✓ Query completed in {elapsed:.1f}s")
                        results = job.get_results()
                        return results

                    elif phase == "ERROR":
                        raise RuntimeError(
                            f"Query failed with error: {job.get_error()}"
                        )

                    elif phase == "ABORTED":
                        raise RuntimeError("Query was aborted")

                    else:
                        # Still running
                        time.sleep(self.config.poll_interval)

            except Exception as e:
                # On 500, try synchronous mode as fallback (sometimes more reliable)
                if (
                    isinstance(e, requests.exceptions.HTTPError)
                    and getattr(e, "response", None) is not None
                    and e.response.status_code == 500
                ):
                    print(f"  → Async failed with 500, trying synchronous mode...")
                    try:
                        job = Gaia.launch_job(query)
                        results = job.get_results()
                        print(f"  ✓ Sync fallback succeeded")
                        return results
                    except Exception as sync_err:
                        print(f"  ✗ Sync fallback also failed: {sync_err}")
                        e = sync_err  # Retry with sync error

                print(f"  ✗ Attempt {attempt+1} failed: {e}")
                print(f"  → Error type: {type(e).__name__}")

                # Try to extract more details from the exception
                if hasattr(e, "response") and e.response is not None:
                    try:
                        print(f"  → Response status: {e.response.status_code}")
                        print(f"  → Response text: {e.response.text}")
                    except Exception:
                        pass

                # Print full traceback for debugging
                print(f"  → Traceback:\n{traceback.format_exc()}")

                if attempt < self.config.max_retries - 1:
                    print(f"  → Retrying in {self.config.retry_delay}s...")
                    time.sleep(self.config.retry_delay)
                else:
                    print(f"  ✗ All retry attempts exhausted for slice {slice_num}")
                    raise

        return None

    def _write_csv_batch(self, table: Table, output_file: Path, write_header: bool):
        """Write table data to CSV file in batches."""
        mode = "w" if write_header else "a"

        with open(output_file, mode, newline="", encoding="utf-8") as f:
            # Convert table to list of dicts for csv.DictWriter
            if len(table) == 0:
                return

            fieldnames = table.colnames
            writer = csv.DictWriter(f, fieldnames=fieldnames)

            if write_header:
                writer.writeheader()

            # Write in batches to manage memory
            for i in range(0, len(table), self.config.batch_size):
                batch = table[i : i + self.config.batch_size]
                for row in batch:
                    writer.writerow({col: row[col] for col in fieldnames})

    def test_query(self, query: str, limit: int = 10) -> Table:
        """
        Test a query with a small limit to verify it works.

        Args:
            query: ADQL query to test.
            limit: Maximum rows to return (default 10).

        Returns:
            Astropy Table with results.
        """
        test_query = f"{query.strip()}"
        if "LIMIT" not in test_query.upper():
            test_query = f"{test_query} LIMIT {limit}"

        print(f"Testing query (limit {limit} rows)...")
        print(f"Query: {test_query}\n")

        job = Gaia.launch_job_async(test_query)
        results = job.get_results()

        print(f"✓ Query successful! Returned {len(results)} rows")
        print(f"Columns: {', '.join(results.colnames)}\n")
        print(results)

        return results

    def get_table_info(self, table_name: str = "gaiadr3.gaia_source"):
        """
        Get information about a Gaia table.

        Args:
            table_name: Full table name (e.g., 'gaiadr3.gaia_source').
        """
        print(f"Loading table info for: {table_name}\n")
        tables = Gaia.load_tables(only_names=True)

        for table in tables:
            if table.name == table_name:
                print(f"Table: {table.name}")
                print(f"Description: {table.description}\n")

                # Load full table metadata
                tables_full = Gaia.load_tables(only_names=False)
                for t in tables_full:
                    if t.name == table_name:
                        print(f"Columns ({len(t.columns)}):")
                        for col in t.columns[:20]:  # Show first 20 columns
                            print(
                                f"  - {col.name}: {col.data_type} - {col.description}"
                            )
                        if len(t.columns) > 20:
                            print(f"  ... and {len(t.columns) - 20} more columns")
                        break
                break
        else:
            print(f"Table {table_name} not found")

    def logout(self):
        """Logout from Gaia service."""
        Gaia.logout()
        print("✓ Logged out from Gaia")

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit - logout on completion."""
        self.logout()
