"""
Demo: Validate GWR dataset with OSMPIDS
"""

if __name__ == "__main__":
    from pathlib import Path
    import pandas as pd

    INPUT_FILE = Path(
        "/data/home/erti/PROJECT_repos/GovTech_Hackathon_2026/ogd-osm-bridge/showcase/GWR/data/3101/eingang_entree_entrata_matched.csv"
    ).resolve()
    OSMPID_COL = "OSMPID"

    assert INPUT_FILE.exists(), f"Input file {INPUT_FILE} does not exist."

    df = pd.read_csv(INPUT_FILE, delimiter="\t")
    df["OSMPID_VALIDATION_RESULT"] = None
    df["OSMPID_VALIDATION_DATETIME"] = None

    for index, row in df.iterrows():
        osmpid = row[OSMPID_COL]

        result = None  # TODO

        df.at[index, "OSMPID_VALIDATION_RESULT"] = str(result)
        df.at[index, "OSMPID_VALIDATION_DATETIME"] = pd.Timestamp.now().isoformat()
