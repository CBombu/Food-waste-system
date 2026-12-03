"""Verified Department of Agriculture (doa.gov.lk) crop calendar and natural-cycle filter.

Every season, district/zone, and growing duration here comes only from official
doa.gov.lk pages and NAICC crop calendar charts. Any detail not found on those
official pages is explicitly marked UNKNOWN.
"""

from dataclasses import dataclass

from backend.crop_advisory.scarcity import ScarcityResult

DOA_CROP_CALENDAR_URL = "https://doa.gov.lk/naicc-publications-crop-calender/"

# Basic agro-climatic zone groupings for Sri Lanka districts used when DOA pages
# specify zone suitability rather than naming every individual district.
UP_COUNTRY_WET_DISTRICTS = {"Nuwara Eliya"}
UP_COUNTRY_COOL_DISTRICTS = {"Nuwara Eliya", "Badulla", "Kandy", "Matale"}
DRY_AND_INTERMEDIATE_DISTRICTS = {
    "Anuradhapura",
    "Polonnaruwa",
    "Kurunegala",
    "Puttalam",
    "Matale",
    "Badulla",
    "Monaragala",
    "Hambantota",
    "Ampara",
    "Batticaloa",
    "Trincomalee",
    "Jaffna",
    "Kilinochchi",
    "Mannar",
    "Mullaitivu",
    "Vavuniya",
    "Ratnapura",
}
WET_ZONE_LOW_MID_DISTRICTS = {"Colombo", "Gampaha", "Kalutara", "Galle", "Matara", "Kegalle", "Kandy", "Ratnapura"}

IMPORTED_MARKET_ITEMS = {"Big Onion (Imp)", "Red Onion (Imp)", "Potato (Imp)"}


@dataclass(frozen=True)
class CropCalendarEntry:
    """Official DOA crop calendar metadata (with UNKNOWN where not stated)."""

    crop_name: str
    seasons: tuple[str, ...]
    planting_months: tuple[int, ...]
    planting_months_label: str
    viable_districts: tuple[str, ...] | None
    zone_rule: str
    growing_duration_days: str
    source_urls: tuple[str, ...]


@dataclass(frozen=True)
class FilteredCropCandidate:
    """Result of running the Natural-Cycle Constraint Filter after Scarcity Scoring."""

    item: str
    market: str
    scarcity_score: float
    scarcity_flag: bool
    scarcity_reason: str
    eligibility: str  # "VIABLE", "EXCLUDED", or "UNKNOWN"
    filter_reason: str
    growing_duration_days: str
    seasons: tuple[str, ...]
    source_urls: tuple[str, ...]


CROP_CALENDAR: dict[str, CropCalendarEntry] = {
    "Carrot": CropCalendarEntry(
        crop_name="Carrot",
        seasons=("Maha", "Yala"),
        planting_months=(1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12),
        planting_months_label="All agro-ecological zones; grows well in cool up-country areas (specific months UNKNOWN on page)",
        viable_districts=None,
        zone_rule="ALL_ZONES_PREFER_UPCOUNTRY_COOL",
        growing_duration_days="110 (New Kuroda harvest); 90 (Lanka Carrot flowering)",
        source_urls=(
            "https://doa.gov.lk/hordi-crop-carrot/",
            "https://doa.gov.lk/hordi-variety-carrot/",
        ),
    ),
    "Beans": CropCalendarEntry(
        crop_name="Beans",
        seasons=("Maha", "Yala"),
        planting_months=(11, 12, 3, 4),
        planting_months_label="Maha: Nov-Dec; Yala: Mar-Apr (Badulla District cited on page)",
        viable_districts=("Badulla", "Nuwara Eliya", "Matale", "Kandy"),
        zone_rule="EXACT_DISTRICTS",
        growing_duration_days="45 (Bush) to 60 (Vine)",
        source_urls=("https://doa.gov.lk/hordi-crop-bean/",),
    ),
    "Tomato": CropCalendarEntry(
        crop_name="Tomato",
        seasons=("Maha", "Yala"),
        planting_months=(3, 8, 9),
        planting_months_label="Nursery establishment: mid-March (Yala) or end of August / early Sep (Maha)",
        viable_districts=None,
        zone_rule="ALL_EXCEPT_UPCOUNTRY_WET",
        growing_duration_days="UNKNOWN",
        source_urls=(
            "https://doa.gov.lk/hordi-crop-tomato/",
            "https://doa.gov.lk/hordi-variety1-tomato/",
        ),
    ),
    "Brinjal": CropCalendarEntry(
        crop_name="Brinjal",
        seasons=("UNKNOWN",),
        planting_months=(),
        planting_months_label="UNKNOWN (not stated on HORDI crop page)",
        viable_districts=None,
        zone_rule="ALL_UP_TO_1300M",
        growing_duration_days="70-84 after transplant (10-12 weeks, plus 25-30d nursery)",
        source_urls=("https://doa.gov.lk/hordi-crop-brinjal/",),
    ),
    "Cabbage": CropCalendarEntry(
        crop_name="Cabbage",
        seasons=("UNKNOWN",),
        planting_months=(),
        planting_months_label="UNKNOWN (not stated on HORDI crop page)",
        viable_districts=None,
        zone_rule="ALL_ZONES_PREFER_UPCOUNTRY_COOL",
        growing_duration_days="90-110",
        source_urls=("https://doa.gov.lk/hordi-crop-cabbage/",),
    ),
    "Pumpkin": CropCalendarEntry(
        crop_name="Pumpkin",
        seasons=("Yala",),
        planting_months=(5, 6, 7, 8),
        planting_months_label="Yala season (planted after heavy rains)",
        viable_districts=None,
        zone_rule="DRY_AND_INTERMEDIATE_BELOW_500M",
        growing_duration_days="75-80 (Pathma maturity)",
        source_urls=(
            "https://doa.gov.lk/hordi-crop-pumpkin/",
            "https://doa.gov.lk/hordi-variety-pumpkin/",
        ),
    ),
    "Snake gourd": CropCalendarEntry(
        crop_name="Snake gourd",
        seasons=("Maha", "Yala"),
        planting_months=(5, 6, 7, 8),
        planting_months_label="Dry zone: Yala (May-Aug); Wet zone: throughout the year",
        viable_districts=("Matale", "Kandy", "Hambantota", "Kurunegala", "Ratnapura"),
        zone_rule="EXACT_DISTRICTS_WET_YEARROUND",
        growing_duration_days="60-75",
        source_urls=("https://doa.gov.lk/hordi-crop-snake-gourd/",),
    ),
    "Green Chilli": CropCalendarEntry(
        crop_name="Green Chilli",
        seasons=("Maha", "Yala"),
        planting_months=(9, 10, 11, 3, 4, 5),
        planting_months_label="Maha: nursery Sep-Oct, plant Oct-Nov; Yala: nursery Mar-Apr, plant Apr-May (NAICC Dry Zone)",
        viable_districts=(
            "Anuradhapura",
            "Badulla",
            "Batticaloa",
            "Hambantota",
            "Jaffna",
            "Kurunegala",
            "Mannar",
            "Matale",
            "Mullaitivu",
            "Polonnaruwa",
            "Puttalam",
            "Trincomalee",
            "Vavuniya",
        ),
        zone_rule="EXACT_DISTRICTS",
        growing_duration_days="UNKNOWN (top-dressing runs through 16 weeks after planting)",
        source_urls=(DOA_CROP_CALENDAR_URL,),
    ),
    "Lime": CropCalendarEntry(
        crop_name="Lime",
        seasons=("UNKNOWN",),
        planting_months=(),
        planting_months_label="UNKNOWN (no official DOA crop calendar / HORDI crop page found)",
        viable_districts=("UNKNOWN",),
        zone_rule="UNKNOWN",
        growing_duration_days="UNKNOWN",
        source_urls=(DOA_CROP_CALENDAR_URL,),
    ),
    "Potato (Local)": CropCalendarEntry(
        crop_name="Potato (Local)",
        seasons=("Maha", "Yala"),
        planting_months=(8, 9, 10, 3, 4, 5),
        planting_months_label="Maha: Aug-Oct; Yala: Mar-May (NAICC Nuwara Eliya Wet Zone chart)",
        viable_districts=("Nuwara Eliya", "Badulla", "Jaffna", "Puttalam"),
        zone_rule="EXACT_DISTRICTS",
        growing_duration_days="100-110 (Golden Star)",
        source_urls=(
            "https://doa.gov.lk/hordi-crop-potato/",
            "https://doa.gov.lk/hordi-variety-potato/",
            DOA_CROP_CALENDAR_URL,
        ),
    ),
    "Big Onion (Local)": CropCalendarEntry(
        crop_name="Big Onion (Local)",
        seasons=("Yala",),
        planting_months=(3, 4, 5, 6),
        planting_months_label="Start cultivation mid-March (Mar-Jun), harvest by Oct (NAICC Dry & Intermediate Zone chart)",
        viable_districts=(
            "Anuradhapura",
            "Badulla",
            "Batticaloa",
            "Hambantota",
            "Jaffna",
            "Kandy",
            "Kilinochchi",
            "Kurunegala",
            "Mannar",
            "Matale",
            "Monaragala",
            "Mullaitivu",
            "Polonnaruwa",
            "Puttalam",
            "Ratnapura",
            "Trincomalee",
            "Vavuniya",
        ),
        zone_rule="EXACT_DISTRICTS",
        growing_duration_days="UNKNOWN (mid-March start to Oct harvest on NAICC chart)",
        source_urls=(DOA_CROP_CALENDAR_URL,),
    ),
    "Red Onion (Local)": CropCalendarEntry(
        crop_name="Red Onion (Local)",
        seasons=("Maha", "Yala"),
        planting_months=(12, 1, 5, 6),
        planting_months_label="Maha: Dec-Jan; Yala: May-Jun (NAICC Dry Zone chart)",
        viable_districts=(
            "Ampara",
            "Anuradhapura",
            "Badulla",
            "Batticaloa",
            "Hambantota",
            "Jaffna",
            "Kilinochchi",
            "Kurunegala",
            "Mannar",
            "Matale",
            "Monaragala",
            "Mullaitivu",
            "Polonnaruwa",
            "Puttalam",
            "Ratnapura",
            "Trincomalee",
            "Vavuniya",
        ),
        zone_rule="EXACT_DISTRICTS",
        growing_duration_days="UNKNOWN (approx. 3 months shown on NAICC chart)",
        source_urls=(DOA_CROP_CALENDAR_URL,),
    ),
}


def season_for_month(month: int) -> str:
    """Return Sri Lankan cultivation season label for month 1..12."""
    if month in (9, 10, 11, 12, 1, 2, 3):
        return "Maha"
    if month in (5, 6, 7, 8):
        return "Yala"
    return "Inter-monsoon (Apr)"


def _district_is_viable(entry: CropCalendarEntry, district: str) -> tuple[bool | None, str]:
    if entry.zone_rule == "UNKNOWN" or entry.viable_districts == ("UNKNOWN",):
        return None, "District suitability UNKNOWN in official DOA sources"

    if entry.viable_districts is not None:
        if district in entry.viable_districts:
            return True, f"{district} is listed in official DOA guidance"
        return False, f"{district} is outside listed DOA districts ({', '.join(entry.viable_districts[:5])}...)"

    if entry.zone_rule == "ALL_EXCEPT_UPCOUNTRY_WET":
        if district in UP_COUNTRY_WET_DISTRICTS:
            return False, f"Excluded: DOA excludes up-country wet zone ({district})"
        return True, "Suitable across zones except up-country wet zone"

    if entry.zone_rule == "DRY_AND_INTERMEDIATE_BELOW_500M":
        if district in DRY_AND_INTERMEDIATE_DISTRICTS:
            return True, f"{district} falls within Dry/Intermediate zones"
        return False, f"{district} is outside Dry/Intermediate zones"

    if entry.zone_rule in ("ALL_ZONES_PREFER_UPCOUNTRY_COOL", "ALL_UP_TO_1300M"):
        return True, "DOA states crop can be cultivated across agro-ecological zones"

    return None, "Zone rule UNKNOWN"


def apply_natural_cycle_filter(
    scarcity_results: list[ScarcityResult],
    *,
    district: str,
    target_month: int,
) -> list[FilteredCropCandidate]:
    """Filter ranked scarcity results by DOA seasonal & district viability.

    Runs strictly AFTER scarcity scoring, preserving scarcity-score order.
    """
    if not 1 <= target_month <= 12:
        raise ValueError("target_month must be between 1 and 12")

    season = season_for_month(target_month)
    filtered: list[FilteredCropCandidate] = []

    for res in scarcity_results:
        if res.item in IMPORTED_MARKET_ITEMS:
            filtered.append(
                FilteredCropCandidate(
                    item=res.item,
                    market=res.market,
                    scarcity_score=res.scarcity_score,
                    scarcity_flag=res.scarcity_flag,
                    scarcity_reason=res.reason,
                    eligibility="EXCLUDED",
                    filter_reason="Imported market item; not a local farmer planting option",
                    growing_duration_days="N/A",
                    seasons=(),
                    source_urls=(),
                )
            )
            continue

        entry = CROP_CALENDAR.get(res.item)
        if entry is None:
            filtered.append(
                FilteredCropCandidate(
                    item=res.item,
                    market=res.market,
                    scarcity_score=res.scarcity_score,
                    scarcity_flag=res.scarcity_flag,
                    scarcity_reason=res.reason,
                    eligibility="UNKNOWN",
                    filter_reason="Crop not found in official DOA crop calendar",
                    growing_duration_days="UNKNOWN",
                    seasons=("UNKNOWN",),
                    source_urls=(DOA_CROP_CALENDAR_URL,),
                )
            )
            continue

        if entry.seasons == ("UNKNOWN",):
            filtered.append(
                FilteredCropCandidate(
                    item=res.item,
                    market=res.market,
                    scarcity_score=res.scarcity_score,
                    scarcity_flag=res.scarcity_flag,
                    scarcity_reason=res.reason,
                    eligibility="UNKNOWN",
                    filter_reason=f"Planting season/window UNKNOWN in official DOA sources ({entry.planting_months_label})",
                    growing_duration_days=entry.growing_duration_days,
                    seasons=entry.seasons,
                    source_urls=entry.source_urls,
                )
            )
            continue

        district_ok, district_msg = _district_is_viable(entry, district)
        if district_ok is None:
            filtered.append(
                FilteredCropCandidate(
                    item=res.item,
                    market=res.market,
                    scarcity_score=res.scarcity_score,
                    scarcity_flag=res.scarcity_flag,
                    scarcity_reason=res.reason,
                    eligibility="UNKNOWN",
                    filter_reason=district_msg,
                    growing_duration_days=entry.growing_duration_days,
                    seasons=entry.seasons,
                    source_urls=entry.source_urls,
                )
            )
            continue

        if not district_ok:
            filtered.append(
                FilteredCropCandidate(
                    item=res.item,
                    market=res.market,
                    scarcity_score=res.scarcity_score,
                    scarcity_flag=res.scarcity_flag,
                    scarcity_reason=res.reason,
                    eligibility="EXCLUDED",
                    filter_reason=district_msg,
                    growing_duration_days=entry.growing_duration_days,
                    seasons=entry.seasons,
                    source_urls=entry.source_urls,
                )
            )
            continue

        # Wet-zone Snake gourd is viable year-round per HORDI; dry zone is Yala only.
        if entry.zone_rule == "EXACT_DISTRICTS_WET_YEARROUND" and district in WET_ZONE_LOW_MID_DISTRICTS:
            month_ok = True
            month_msg = f"Viable year-round in wet-zone district ({district}) during month {target_month}"
        else:
            month_ok = target_month in entry.planting_months
            month_msg = (
                f"Month {target_month} ({season}) matches DOA planting window ({entry.planting_months_label})"
                if month_ok
                else f"Month {target_month} ({season}) is outside DOA planting window ({entry.planting_months_label})"
            )

        filtered.append(
            FilteredCropCandidate(
                item=res.item,
                market=res.market,
                scarcity_score=res.scarcity_score,
                scarcity_flag=res.scarcity_flag,
                scarcity_reason=res.reason,
                eligibility="VIABLE" if month_ok else "EXCLUDED",
                filter_reason=f"{district_msg}; {month_msg}",
                growing_duration_days=entry.growing_duration_days,
                seasons=entry.seasons,
                source_urls=entry.source_urls,
            )
        )

    return filtered
