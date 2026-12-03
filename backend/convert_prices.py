"""Convert the raw vegetablesSriLanka R data file (.rda) into a cleaned CSV file."""

from pathlib import Path

import numpy as np
import pyreadr

RAW_RDA_PATH = Path("data/raw/vegetablesSriLanka/data/vegetables.srilanka.rda")
PROCESSED_CSV_PATH = Path("data/processed/vegetables_srilanka.csv")
DATASET_KEY = "vegetables.srilanka"


def convert_rda_to_csv(raw_path: Path, csv_path: Path, dataset_key: str) -> tuple[int, int]:
    """Read raw .rda data, mark Price <= 0 as missing in processed output only, and save CSV."""
    result = pyreadr.read_r(str(raw_path))
    if dataset_key not in result:
        raise KeyError(f"Expected '{dataset_key}' in {raw_path}, found {list(result.keys())}")

    df = result[dataset_key].copy()

    # Keep raw data untouched; in processed CSV only, treat 0.00 (or <= 0) as suspected missing.
    non_positive_mask = df["Price"].notna() & (df["Price"] <= 0)
    non_positive_count = int(non_positive_mask.sum())
    df.loc[non_positive_mask, "Price"] = np.nan

    csv_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(csv_path, index=False, encoding="utf-8")
    return len(df), non_positive_count


if __name__ == "__main__":
    row_count, converted_zero_count = convert_rda_to_csv(RAW_RDA_PATH, PROCESSED_CSV_PATH, DATASET_KEY)
    print(f"Saved {row_count} rows to {PROCESSED_CSV_PATH}")
    print(f"Converted {converted_zero_count} prices <= 0 to missing (NaN) in processed CSV only")
