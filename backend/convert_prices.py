"""Convert the raw vegetablesSriLanka R data file (.rda) into a CSV file."""

from pathlib import Path

import pyreadr

RAW_RDA_PATH = Path("data/raw/vegetablesSriLanka/data/vegetables.srilanka.rda")
PROCESSED_CSV_PATH = Path("data/processed/vegetables_srilanka.csv")
DATASET_KEY = "vegetables.srilanka"


def convert_rda_to_csv(raw_path: Path, csv_path: Path, dataset_key: str) -> int:
    """Read an R .rda dataset and save it as a UTF-8 CSV without row numbers."""
    result = pyreadr.read_r(str(raw_path))
    if dataset_key not in result:
        raise KeyError(f"Expected '{dataset_key}' in {raw_path}, found {list(result.keys())}")

    df = result[dataset_key]
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(csv_path, index=False, encoding="utf-8")
    return len(df)


if __name__ == "__main__":
    row_count = convert_rda_to_csv(RAW_RDA_PATH, PROCESSED_CSV_PATH, DATASET_KEY)
    print(f"Saved {row_count} rows to {PROCESSED_CSV_PATH}")
