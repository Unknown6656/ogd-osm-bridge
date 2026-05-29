"""
Demo: Validate GWR dataset with OSMPIDS
"""

import osmpid_core
from osmpid_core.parser import serialize
from osmpid_core.parser import parse
from osmpid_core.osm_client import GeoParquetClient, OsmApiClient
from pathlib import Path
import pandas as pd

if __name__ == "__main__":

    INPUT_FILE = Path(
        "/data/home/erti/PROJECT_repos/GovTech_Hackathon_2026/ogd-osm-bridge/showcase/GWR/data/3101/eingang_entree_entrata_matched.csv"
    ).resolve()
    OUTPUT_FILE = INPUT_FILE.parent / f"{INPUT_FILE.stem}_validated{INPUT_FILE.suffix}"
    OSMPID_COL = "OSMPID"

    assert INPUT_FILE.exists(), f"Input file {INPUT_FILE} does not exist."

    df = pd.read_csv(INPUT_FILE, delimiter="\t")
    df["OSMPID_VALIDATION_RESULT"] = None
    df["OSMPID_VALIDATION_DATETIME"] = None

    STOP = 100  # set to None to process all rows

    for index, row in df.iterrows():
        osmpid = row[OSMPID_COL]

        osm_client = OsmApiClient()

        try:
            osmpid_parsed = parse(osmpid)
            result = osmpid_core.validate(pid=osmpid_parsed, client=osm_client)
            
            print(f"Validating {index} - OSMPID: {osmpid} -> Result: {result.status}")

            df.at[index, "OSMPID_VALIDATION_RESULT"] = str(result)
            df.at[index, "OSMPID_VALIDATION_DATETIME"] = pd.Timestamp.now().isoformat()
        except Exception as e:
            print(f"Error parsing OSMPID {osmpid} at index {index}: {e}")
        
        if index >= STOP:
            print(f"Reached stop limit of {STOP} rows. Stopping validation.")
            break
    
    df.to_csv(OUTPUT_FILE, index=False, sep="\t")
    
    print(f"Validation completed. Results saved to {OUTPUT_FILE}")