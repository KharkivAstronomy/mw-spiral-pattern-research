import logging
import sys
from src.ingest import GaiaDownloader, DownloadConfig
from src.utils import time_execution

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)

logger = logging.getLogger(__name__)


@time_execution
def ingest_stage():
    """Ingest stage."""
    # Custom configuration
    config = DownloadConfig(
        ra_slices=180,  # 2 degrees per slice
        output_dir="data/v0.1/ingest",
        poll_interval=30.0,  # Poll every 3 seconds
        max_retries=5,  # More retry attempts
        retry_delay=5.0,  # Longer delay between retries
    )

    # GSP-Phot columns (teff, logg, distance) are in gaiadr3.astrophysical_parameters,
    # not gaia_source. Use LEFT JOIN to include them (NULL when not available).
    query = """
    SELECT
    -- Identifiers
    g.source_id,
    
    -- Sky coordinates (ICRS + Galactic)
    g.ra, g.ra_error,
    g.dec, g.dec_error,
    
    -- Astrometric parameters + errors
    g.parallax, g.parallax_error, g.parallax_over_error,
    g.pmra, g.pmra_error,
    g.pmdec, g.pmdec_error,
    
    -- Radial velocity
    g.radial_velocity,
    g.radial_velocity_error,
    
    -- Photometry (magnitudes)
    g.phot_g_mean_mag,
    g.phot_bp_mean_mag,
    g.phot_rp_mean_mag,
    g.bp_rp, g.bp_g, g.g_rp,
    g.phot_bp_rp_excess_factor,
    g.pseudocolour, g.pseudocolour_error,
    
    -- Astrometric quality flags
    g.ruwe,
    g.astrometric_excess_noise,
    g.astrometric_excess_noise_sig,
    g.astrometric_sigma5d_max,
    g.visibility_periods_used,
    g.astrometric_n_good_obs_al,
    g.astrometric_params_solved,
    g.nu_eff_used_in_astrometry,
    
    -- Mean astrophysical parameters (GSP-Phot, from separate table)
    ap.teff_gspphot,        ap.teff_gspphot_lower,        ap.teff_gspphot_upper,
    ap.logg_gspphot,        ap.logg_gspphot_lower,        ap.logg_gspphot_upper,
    ap.distance_gspphot,    ap.distance_gspphot_lower,    ap.distance_gspphot_upper

    FROM gaiadr3.gaia_source AS g
    LEFT JOIN gaiadr3.astrophysical_parameters AS ap ON g.source_id = ap.source_id
    WHERE g.radial_velocity IS NOT NULL
      AND g.parallax_over_error > 5
      AND g.ruwe < 1.4
    """

    with GaiaDownloader(env_file=".env", config=config) as downloader:
        downloader.download_chunked(
            query,
            output_name="gaia_dr3_rv_stars",
            ra_column="g.ra",  # gaia_source alias in JOIN query
        )


@time_execution
def run_pipeline():
    """Run the pipeline."""
    logger.info("Starting pipeline execution...")
    ingest_stage()
    logger.info("Pipeline execution completed.")


if __name__ == "__main__":
    run_pipeline()
