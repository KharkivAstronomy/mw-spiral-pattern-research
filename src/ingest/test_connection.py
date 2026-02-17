#!/usr/bin/env python3
"""
Quick test script to verify Gaia connection and credentials.

Run this after setting up your .env file to ensure everything works.
"""

import sys
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))

from src.ingest import GaiaDownloader


def test_connection():
    """Test Gaia authentication and basic query."""

    print("=" * 70)
    print("Gaia DR3 Connection Test")
    print("=" * 70)

    try:
        # Initialize downloader (tests authentication)
        print("\n1. Testing authentication...")
        downloader = GaiaDownloader()
        print("   ✓ Authentication successful!\n")

        # Test a simple query
        print("2. Testing simple query...")
        query = """
            SELECT TOP 5
                source_id, ra, dec, parallax, phot_g_mean_mag
            FROM gaiadr3.gaia_source
            WHERE parallax > 10
        """

        results = downloader.test_query(query, limit=5)
        print(f"   ✓ Query successful! Retrieved {len(results)} rows\n")

        # Show column info
        print("3. Testing table metadata...")
        print("\nGaia DR3 Source Table (first 10 columns):")
        downloader.get_table_info("gaiadr3.gaia_source")

        # Cleanup
        downloader.logout()

        print("\n" + "=" * 70)
        print("✓ All tests passed! Your setup is working correctly.")
        print("=" * 70)

        return True

    except ValueError as e:
        print(f"\n✗ Configuration Error: {e}")
        print("\nPlease ensure your .env file is set up correctly:")
        print("  1. Copy .env.example to .env")
        print("  2. Add your Gaia credentials to .env")
        print("  3. Register at: https://gea.esac.esa.int/archive/\n")
        return False

    except Exception as e:
        print(f"\n✗ Unexpected Error: {e}")
        print("\nPlease check:")
        print("  - Your internet connection")
        print("  - Your Gaia credentials are correct")
        print("  - Dependencies are installed: pip install -r deps/python_requirements.txt\n")
        return False


if __name__ == "__main__":
    success = test_connection()
    sys.exit(0 if success else 1)
