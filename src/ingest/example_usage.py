"""
Example usage of the Gaia DR3 chunked downloader.

This script demonstrates different use cases for downloading Gaia data.
"""

from gaia_downloader import GaiaDownloader, DownloadConfig


def example_basic_download():
    """Basic example: Download stars with good parallax measurements."""

    query = """
        SELECT
            source_id, ra, dec, parallax, parallax_error,
            pmra, pmdec, phot_g_mean_mag, bp_rp
        FROM gaiadr3.gaia_source
        WHERE parallax > 1
            AND parallax_over_error > 5
            AND phot_g_mean_mag < 16
    """

    with GaiaDownloader() as downloader:
        # First, test the query
        print("Testing query...")
        downloader.test_query(query, limit=5)

        # Download with 360 RA slices (1 degree each)
        output_file = downloader.download_chunked(
            query,
            ra_slices=360,
            output_name="nearby_stars"
        )

        print(f"\nData saved to: {output_file}")


def example_custom_config():
    """Example with custom configuration."""

    # Custom configuration
    config = DownloadConfig(
        ra_slices=180,          # 2 degrees per slice
        output_dir="data/custom",
        batch_size=5000,        # Smaller batches
        poll_interval=3.0,      # Poll every 3 seconds
        max_retries=5,          # More retry attempts
        retry_delay=15.0        # Longer delay between retries
    )

    query = """
        SELECT
            source_id, ra, dec, parallax, pmra, pmdec,
            radial_velocity, phot_g_mean_mag
        FROM gaiadr3.gaia_source
        WHERE radial_velocity IS NOT NULL
            AND parallax > 0.5
    """

    with GaiaDownloader(config=config) as downloader:
        downloader.download_chunked(query, output_name="rv_stars")


def example_with_progress_callback():
    """Example with progress tracking."""

    def progress_callback(slice_num, total_slices, rows_downloaded):
        """Custom progress callback."""
        percent = (slice_num / total_slices) * 100
        print(f"\n📊 Progress: {percent:.1f}% ({slice_num}/{total_slices} slices)")
        print(f"   Total rows downloaded: {rows_downloaded:,}")

        # Could send to a monitoring system, update a progress bar, etc.

    query = """
        SELECT
            source_id, ra, dec, parallax, pmra, pmdec
        FROM gaiadr3.gaia_source
        WHERE parallax > 2
    """

    with GaiaDownloader() as downloader:
        downloader.download_chunked(
            query,
            ra_slices=90,  # 4 degrees per slice
            progress_callback=progress_callback
        )


def example_explore_tables():
    """Example: Explore available Gaia tables and columns."""

    with GaiaDownloader() as downloader:
        # Get info about the main Gaia source table
        downloader.get_table_info("gaiadr3.gaia_source")

        # You can also explore other tables:
        # downloader.get_table_info("gaiadr3.astrophysical_parameters")
        # downloader.get_table_info("gaiadr3.gaia_source_lite")


def example_spiral_arm_tracers():
    """Example: Download spiral arm tracer objects."""

    query = """
        SELECT
            source_id, ra, dec, parallax, parallax_error,
            pmra, pmdec, radial_velocity,
            phot_g_mean_mag, bp_rp,
            l, b  -- Galactic coordinates
        FROM gaiadr3.gaia_source
        WHERE parallax > 0.3
            AND parallax_over_error > 5
            AND phot_g_mean_mag < 14
            AND ABS(b) < 10  -- Close to galactic plane
    """

    config = DownloadConfig(
        ra_slices=720,  # 0.5 degree slices for better resolution
        output_dir="data/spiral_tracers"
    )

    with GaiaDownloader(config=config) as downloader:
        print("Downloading spiral arm tracer candidates...\n")

        # Test first
        downloader.test_query(query, limit=10)

        # Download
        output_file = downloader.download_chunked(
            query,
            output_name="spiral_arm_tracers"
        )

        print(f"\n✓ Spiral arm tracers saved to: {output_file}")


if __name__ == "__main__":
    print("=" * 70)
    print("Gaia DR3 Chunked Downloader - Examples")
    print("=" * 70)

    # Uncomment the example you want to run:

    # example_basic_download()
    # example_custom_config()
    # example_with_progress_callback()
    # example_explore_tables()
    example_spiral_arm_tracers()

    print("\n✓ All done!")
