"""Build numeric DOT airport ID to 3-letter IATA code mapping from DOT lookup tables."""

from pathlib import Path
import re
import pandas as pd

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/clean")


def normalize_name(s: pd.Series) -> pd.Series:
    """Trim, uppercase, and collapse repeated whitespace."""
    return (
        s.fillna("")
        .astype(str)
        .str.strip()
        .str.upper()
        .str.replace(r"\s+", " ", regex=True)
    )


def main() -> None:
    CLEAN_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Load DOT lookup tables
    l_id = pd.read_csv(
        RAW_DIR / "L_AIRPORT_ID.csv",
        dtype={"Code": "string", "Description": "string"},
    )
    l_iata = pd.read_csv(
        RAW_DIR / "L_AIRPORT.csv",
        sep="#",
        header=None,
        names=["IATA_CODE", "Description"],
        dtype="string",
    )
    airports = pd.read_csv(RAW_DIR / "airports.csv", dtype="string")
    valid_iata = set(airports["IATA_CODE"].dropna().str.strip().unique())

    # Normalize descriptions for exact join
    l_id["norm_desc"] = normalize_name(l_id["Description"])
    l_iata["norm_desc"] = normalize_name(l_iata["Description"])
    l_iata["IATA_CODE"] = l_iata["IATA_CODE"].str.strip()

    # Keep only 3-letter uppercase IATA codes that exist in airports.csv
    l_iata_valid = l_iata[
        l_iata["IATA_CODE"].str.match(r"^[A-Z]{3}$", na=False)
        & l_iata["IATA_CODE"].isin(valid_iata)
    ].drop_duplicates(subset=["norm_desc", "IATA_CODE"])

    # Join on normalized description
    merged = l_id.merge(
        l_iata_valid[["norm_desc", "IATA_CODE"]],
        on="norm_desc",
        how="inner",
    )

    # Assert each numeric ID maps to EXACTLY ONE IATA code
    id_counts = merged.groupby("Code")["IATA_CODE"].nunique()
    ambiguous_ids = id_counts[id_counts > 1]
    assert ambiguous_ids.empty, f"Ambiguous IDs mapping to >1 IATA: {ambiguous_ids.to_dict()}"

    mapping = (
        merged[["Code", "IATA_CODE", "Description"]]
        .drop_duplicates(subset=["Code"])
        .rename(columns={"Code": "AIRPORT_ID"})
        .sort_values("AIRPORT_ID")
        .reset_index(drop=True)
    )

    # Assert every mapped IATA code exists in airports.csv
    assert set(mapping["IATA_CODE"]).issubset(valid_iata), "Mapped IATA codes not in airports.csv!"

    out_path = CLEAN_DIR / "airport_id_to_iata.csv"
    mapping.to_csv(out_path, index=False)
    print(f"Saved {len(mapping):,} ID -> IATA mappings to {out_path}")

    # Check which numeric IDs in flights_unmapped_airports.csv could NOT be mapped
    unmapped_flights = pd.read_csv(
        CLEAN_DIR / "flights_unmapped_airports.csv",
        usecols=["ORIGIN_AIRPORT", "DESTINATION_AIRPORT"],
        dtype="string",
    )
    all_codes = pd.concat(
        [unmapped_flights["ORIGIN_AIRPORT"], unmapped_flights["DESTINATION_AIRPORT"]],
        ignore_index=True,
    )
    numeric_counts = all_codes[all_codes.str.isdigit().fillna(False)].value_counts()

    mapped_ids = set(mapping["AIRPORT_ID"])
    unmapped_ids = [idx for idx in numeric_counts.index if idx not in mapped_ids]

    id_to_desc = dict(zip(l_id["Code"], l_id["Description"]))
    print(f"\nNumeric IDs in sample that could NOT be mapped: {len(unmapped_ids)}")
    for uid in unmapped_ids:
        desc = id_to_desc.get(uid, "<not found in L_AIRPORT_ID.csv>")
        print(f"  ID={uid} | rows_affected={numeric_counts[uid]:,} | name={desc}")


if __name__ == "__main__":
    main()
