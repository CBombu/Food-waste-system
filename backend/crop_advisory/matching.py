"""Farmer-level crop matching and ranking (Component B, step 3 of pipeline)."""

from dataclasses import dataclass

from backend.crop_advisory.crop_calendar import FilteredCropCandidate

WATER_SENSITIVE_CROPS = {"Beans", "Tomato", "Carrot", "Potato (Local)", "Big Onion (Local)"}
SMALLHOLDER_INTENSIVE_CROPS = {"Beans", "Tomato", "Carrot", "Green Chilli"}
EXTENSIVE_FIELD_CROPS = {"Pumpkin", "Big Onion (Local)", "Potato (Local)"}


@dataclass(frozen=True)
class FarmerRecommendation:
    """One ranked, non-mandatory crop suggestion tailored to a farmer profile."""

    rank: int
    crop_name: str
    market: str
    scarcity_score: float
    match_score: float
    growing_duration_days: str
    non_mandatory: bool
    reason: str
    mock_sms_text: str
    source_urls: tuple[str, ...]
    is_simulated: int


def rank_crops_for_farmer(
    *,
    farmer_name: str,
    district: str,
    land_extent_acres: float,
    irrigation_type: str,
    past_crops: str,
    filtered_candidates: list[FilteredCropCandidate],
    max_suggestions: int = 3,
    is_simulated: int = 1,
) -> list[FarmerRecommendation]:
    """Rank up to 2-3 VIABLE crops for a farmer with explainable reasons and mock SMS."""
    past_set = {c.strip().lower() for c in past_crops.split(",") if c.strip()}
    viable = [c for c in filtered_candidates if c.eligibility == "VIABLE"]

    scored_rows: list[tuple[float, FilteredCropCandidate, list[str]]] = []
    for cand in viable:
        reasons: list[str] = []
        # 1. Market scarcity weight (0..65 pts)
        score = 0.65 * cand.scarcity_score
        reasons.append(f"scarcity score {cand.scarcity_score:.1f}/100 ({cand.market})")

        # 2. Irrigation suitability (up to 15 pts)
        irr = irrigation_type.lower()
        if cand.item in WATER_SENSITIVE_CROPS:
            if irr in ("irrigated", "mixed"):
                score += 15.0
                reasons.append(f"{irrigation_type} water suits {cand.item}")
            else:
                score += 3.0
                reasons.append(f"rainfed farm needs careful moisture timing for {cand.item}")
        else:
            score += 12.0
            reasons.append(f"{irrigation_type} setup fits {cand.item}")

        # 3. Crop rotation diversity (up to 15 pts)
        if cand.item.lower() not in past_set:
            score += 15.0
            reasons.append("rotates away from your past crops")
        else:
            score += 5.0
            reasons.append("matches your past crop experience")

        # 4. Land extent fit (up to 5 pts)
        if cand.item in EXTENSIVE_FIELD_CROPS and land_extent_acres >= 1.0:
            score += 5.0
        elif cand.item in SMALLHOLDER_INTENSIVE_CROPS and land_extent_acres <= 2.0:
            score += 5.0
        else:
            score += 2.5

        scored_rows.append((round(min(score, 100.0), 1), cand, reasons))

    scored_rows.sort(key=lambda row: (row[0], row[1].scarcity_score), reverse=True)
    top_n = scored_rows[: max(1, min(max_suggestions, 3))]

    tag = "[SIMULATED]" if is_simulated else "[PILOT]"
    recommendations: list[FarmerRecommendation] = []
    for idx, (match_score, cand, parts) in enumerate(top_n, start=1):
        full_reason = (
            f"Rank #{idx} ({match_score:.1f}/100): "
            + "; ".join(parts)
            + f". DOA check: {cand.filter_reason}. "
            + "Optional suggestion only; final planting decision remains with the farmer."
        )
        sms = (
            f"{tag} Advisory for {district} (#{idx}): Consider {cand.item} "
            f"(scarcity {cand.scarcity_score:.0f}/100, {cand.growing_duration_days}d). "
            f"Optional advice only - HARTI-style demo."
        )[:300]
        recommendations.append(
            FarmerRecommendation(
                rank=idx,
                crop_name=cand.item,
                market=cand.market,
                scarcity_score=cand.scarcity_score,
                match_score=match_score,
                growing_duration_days=cand.growing_duration_days,
                non_mandatory=True,
                reason=full_reason,
                mock_sms_text=sms,
                source_urls=cand.source_urls,
                is_simulated=is_simulated,
            )
        )

    return recommendations
