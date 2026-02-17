# Gaia DR3 Chunked Downloader

A high-level Python API for downloading large datasets from Gaia DR3 with automatic query chunking, progress tracking, and batched CSV output.

## Features

- **Automatic Authentication**: Reads credentials from `.env` file
- **Async Query Execution**: Uses Gaia TAP+ asynchronous jobs for large datasets
- **RA-based Chunking**: Automatically splits queries by Right Ascension (RA) to manage large downloads
- **Progress Tracking**: Real-time progress updates and optional callbacks
- **Batched CSV Output**: Memory-efficient writing to CSV files
- **Error Handling**: Automatic retries with configurable backoff
- **Context Manager Support**: Clean resource management with `with` statement

## Installation

1. Install dependencies:
```bash
pip install -r deps/python_requirements.txt
```

2. Set up credentials:
```bash
# Copy the example .env file
cp .env.example .env

# Edit .env with your Gaia archive credentials
# Register at: https://gea.esac.esa.int/archive/
```

Your `.env` file should contain:
```
GAIA_USERNAME=your_username
GAIA_PASSWORD=your_password
```

## Quick Start

### Basic Usage

```python
from src.ingest import GaiaDownloader

# Simple query for nearby stars
query = """
    SELECT source_id, ra, dec, parallax, pmra, pmdec
    FROM gaiadr3.gaia_source
    WHERE parallax > 1
"""

# Download with automatic chunking
with GaiaDownloader() as downloader:
    output_file = downloader.download_chunked(
        query,
        ra_slices=360,  # Split by 1-degree RA slices
        output_name="nearby_stars"
    )
```

### Custom Configuration

```python
from src.ingest import GaiaDownloader, DownloadConfig

# Configure download behavior
config = DownloadConfig(
    ra_slices=180,          # 2-degree RA slices
    output_dir="data/custom",
    batch_size=5000,        # CSV batch write size
    poll_interval=3.0,      # Query status poll interval (seconds)
    max_retries=5,          # Max retry attempts per slice
    retry_delay=15.0        # Delay between retries (seconds)
)

with GaiaDownloader(config=config) as downloader:
    downloader.download_chunked(query)
```

### Progress Tracking

```python
def progress_callback(slice_num, total_slices, rows_downloaded):
    percent = (slice_num / total_slices) * 100
    print(f"Progress: {percent:.1f}% - {rows_downloaded:,} rows")

with GaiaDownloader() as downloader:
    downloader.download_chunked(
        query,
        progress_callback=progress_callback
    )
```

## API Reference

### GaiaDownloader

Main class for downloading Gaia data.

#### `__init__(env_file=None, config=None)`

Initialize the downloader.

**Parameters:**
- `env_file` (str, optional): Path to `.env` file. Defaults to project root `.env`.
- `config` (DownloadConfig, optional): Download configuration.

#### `download_chunked(query, ra_slices=None, output_name=None, progress_callback=None)`

Download data with automatic RA-based chunking.

**Parameters:**
- `query` (str): ADQL query string. RA filtering is added automatically.
- `ra_slices` (int, optional): Number of RA slices (default: 360).
- `output_name` (str, optional): Output filename without extension.
- `progress_callback` (callable, optional): Progress callback function.

**Returns:**
- `Path`: Path to output CSV file.

**Example Query:**
```python
query = """
    SELECT
        source_id, ra, dec, parallax,
        pmra, pmdec, radial_velocity
    FROM gaiadr3.gaia_source
    WHERE parallax > 0.5
        AND parallax_over_error > 5
"""
```

The downloader automatically adds RA constraints like:
```sql
WHERE (ra >= 0.0 AND ra < 1.0) AND (parallax > 0.5 AND parallax_over_error > 5)
```

#### `test_query(query, limit=10)`

Test a query with a small result limit.

**Parameters:**
- `query` (str): ADQL query to test.
- `limit` (int): Maximum rows to return (default: 10).

**Returns:**
- `Table`: Astropy table with results.

#### `get_table_info(table_name="gaiadr3.gaia_source")`

Get information about a Gaia table and its columns.

**Parameters:**
- `table_name` (str): Full table name.

### DownloadConfig

Configuration dataclass for download operations.

**Attributes:**
- `ra_slices` (int): Number of RA slices (default: 360)
- `output_dir` (str): Output directory (default: "data/gaia")
- `batch_size` (int): CSV batch write size (default: 10000)
- `poll_interval` (float): Job status poll interval in seconds (default: 5.0)
- `max_retries` (int): Maximum retry attempts (default: 3)
- `retry_delay` (float): Delay between retries in seconds (default: 10.0)
- `output_format` (str): Output format (default: "csv")

## How It Works

### RA Chunking Strategy

The downloader splits queries by Right Ascension (RA) to manage large datasets:

1. **RA Range**: 0° to 360° is divided into N slices
2. **Slice Size**: Each slice covers 360°/N
3. **Sequential Processing**: Slices are processed one at a time
4. **Result Aggregation**: Results are appended to a single CSV file

**Example with 360 slices:**
- Slice 1: RA ∈ [0.0°, 1.0°)
- Slice 2: RA ∈ [1.0°, 2.0°)
- ...
- Slice 360: RA ∈ [359.0°, 360.0°)

### Async Query Execution

1. Query is submitted to Gaia TAP+ as an async job
2. Job status is polled at regular intervals
3. Results are retrieved when job completes
4. Automatic retry on failure

### Memory-Efficient Output

- Results are written to CSV in configurable batches
- Only one RA slice is held in memory at a time
- Large datasets can be downloaded without memory issues

## Examples

See `example_usage.py` for complete examples:

- Basic download
- Custom configuration
- Progress tracking
- Exploring Gaia tables
- Downloading spiral arm tracers

Run an example:
```bash
python src/ingest/example_usage.py
```

## Common Queries

### Nearby Stars (d < 1 kpc)

```python
query = """
    SELECT source_id, ra, dec, parallax, pmra, pmdec, phot_g_mean_mag
    FROM gaiadr3.gaia_source
    WHERE parallax > 1 AND parallax_over_error > 5
"""
```

### Stars with Radial Velocities

```python
query = """
    SELECT source_id, ra, dec, parallax, pmra, pmdec, radial_velocity
    FROM gaiadr3.gaia_source
    WHERE radial_velocity IS NOT NULL AND parallax > 0.5
"""
```

### Galactic Plane Objects (Spiral Arm Tracers)

```python
query = """
    SELECT source_id, ra, dec, l, b, parallax, pmra, pmdec
    FROM gaiadr3.gaia_source
    WHERE ABS(b) < 10 AND parallax > 0.3 AND parallax_over_error > 5
"""
```

## Troubleshooting

### Authentication Issues

**Error:** "GAIA_USERNAME and GAIA_PASSWORD must be set"

**Solution:**
- Ensure `.env` file exists in project root
- Check credentials are correct
- Register at https://gea.esac.esa.int/archive/ if needed

### Query Timeouts

**Error:** "Query execution time exceeds limit"

**Solution:**
- Increase `ra_slices` to make smaller chunks
- Add more restrictive WHERE conditions
- Use async mode (automatically used by this downloader)

### Memory Issues

**Error:** "MemoryError" or system slowdown

**Solution:**
- Reduce `batch_size` in DownloadConfig
- Increase `ra_slices` to process smaller chunks
- Ensure only necessary columns are selected

## Performance Tips

1. **Optimal RA Slices**:
   - For millions of rows: 360-720 slices
   - For billions of rows: 1440+ slices (0.25° per slice)

2. **Query Optimization**:
   - Select only needed columns
   - Add WHERE conditions to reduce result size
   - Use indexed columns (source_id, ra, dec, parallax)

3. **Network Considerations**:
   - Adjust `poll_interval` based on query complexity
   - Increase `retry_delay` for unstable connections

## References

- [Gaia Archive](https://gea.esac.esa.int/archive/)
- [Gaia DR3 Documentation](https://gea.esac.esa.int/archive/documentation/GDR3/)
- [Astroquery Gaia Documentation](https://astroquery.readthedocs.io/en/stable/gaia/gaia.html)
- [ADQL Reference](http://www.ivoa.net/documents/ADQL/)

## License

Part of the MW Spiral Pattern Research project.
