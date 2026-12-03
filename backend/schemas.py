"""Pydantic schemas and input validation for Component A API endpoints."""

import math
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ProductCreate(BaseModel):
    """Payload to register a new produce item."""

    name: str = Field(..., min_length=1, max_length=120)
    category: str = Field(..., min_length=1, max_length=40)
    unit_weight_g: float = Field(..., gt=0)
    supplier_lead_time_hours: float = Field(..., gt=0)
    expected_sales_rate_g_per_hr: float = Field(..., ge=0)
    is_simulated: int = Field(default=1, ge=0, le=1)

    @field_validator("name", "category")
    @classmethod
    def _strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("must not be blank")
        return cleaned


class ProductRead(ProductCreate):
    """Product record returned by the API."""

    id: int
    model_config = ConfigDict(from_attributes=True)


class SensorRead(BaseModel):
    """Registered sensor node returned by the API."""

    sensor_id: str
    shelf_id: int
    product_id: int
    status: str
    is_simulated: int
    model_config = ConfigDict(from_attributes=True)


class ReadingCreate(BaseModel):
    """Weight reading payload sent by a sensor node or simulator."""

    sensor_id: str = Field(..., min_length=1, max_length=60)
    timestamp: datetime
    weight_g: float
    is_simulated: int = Field(default=1, ge=0, le=1)

    @field_validator("sensor_id")
    @classmethod
    def _validate_sensor_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("sensor_id must not be blank")
        return cleaned

    @field_validator("weight_g")
    @classmethod
    def _validate_weight_g(cls, value: float) -> float:
        if not math.isfinite(value) or value < 0:
            raise ValueError("weight_g must be 0 or greater (cannot be negative)")
        return value

    @field_validator("timestamp")
    @classmethod
    def _validate_not_future(cls, value: datetime) -> datetime:
        utc_value = value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)
        if utc_value > datetime.now(timezone.utc):
            raise ValueError("timestamp cannot be in the future")
        return utc_value


class ReadingRead(BaseModel):
    """Stored reading record returned by the API."""

    id: int
    sensor_id: str
    timestamp: str
    weight_g: float
    is_simulated: int
    created_at: str
    model_config = ConfigDict(from_attributes=True)


class SensorStockStatus(BaseModel):
    """Live stock count, depletion rate, and stock-out projection for a sensor."""

    sensor_id: str
    store_name: str
    aisle_name: str
    shelf_code: str
    qr_rfid_tag: str
    product_id: int
    product_name: str
    category: str
    unit_weight_g: float
    latest_timestamp: str | None
    latest_weight_g: float | None
    estimated_units: float | None
    depletion_rate_g_per_hr: float | None
    depletion_rate_units_per_hr: float | None
    hours_until_stockout: float | None
    projected_stockout_at: str | None
    restock_intervals_ignored: int
    depleting_intervals_used: int
    status: str
    is_simulated: int


class AlertEvaluateRequest(BaseModel):
    """Optional configurable threshold overrides when evaluating alerts."""

    spoilage_ratio_threshold: float = Field(default=0.25, gt=0, lt=1)
    soft_fruit_spoilage_ratio_threshold: float = Field(default=0.35, gt=0, lt=1)
    reorder_lead_time_buffer_hours: float = Field(default=0.0, ge=0)


class AlertRead(BaseModel):
    """Reorder suggestion or spoilage-risk flag returned by the API."""

    id: int
    sensor_id: str
    product_id: int
    alert_type: str
    reason: str
    projected_stockout_at: str | None
    mock_channel_payload: str | None
    is_simulated: int
    created_at: str
    model_config = ConfigDict(from_attributes=True)


class AggregatedProductSummary(BaseModel):
    """Store-wide aggregated stock total for one product."""

    product_id: int
    product_name: str
    category: str
    sensor_count: int
    total_weight_g: float
    total_estimated_units: float
    avg_depletion_rate_g_per_hr: float | None
    is_simulated: int


class WeeklyWastageReport(BaseModel):
    """Weekly simulated shelf summary (never claims measured real-store savings)."""

    mode: str
    generated_at: str
    active_sensors: int
    total_readings: int
    total_stock_kg: float
    total_estimated_units: float
    restock_events_detected: int
    reorder_suggestions_count: int
    spoilage_risk_count: int
    flagged_spoilage_products: list[str]
    aggregated_products: list[AggregatedProductSummary]
    benchmark_note: str


class WeeklyBaselinePoint(BaseModel):
    """One week of vegetable price vs. its past-only multi-year seasonal baseline."""

    item: str
    market: str
    type: str
    week_start: str
    iso_year: int
    week_of_year: int
    weekly_price_lkr: float
    days_observed: int
    baseline_price_lkr: float | None
    baseline_q25_lkr: float | None
    baseline_q75_lkr: float | None
    prior_years_count: int
    ratio_to_baseline: float | None
    status: str


class ScarcityForecastItem(BaseModel):
    """Explainable 4-to-8-week scarcity score for one vegetable/market/type."""

    item: str
    market: str
    price_type: str
    as_of_week: str
    latest_price_lkr: float
    baseline_price_lkr: float
    forward_4_8w_baseline_lkr: float
    ratio_to_baseline: float
    excess_4w_trend_pct: float
    scarcity_score: float
    scarcity_flag: bool
    reason: str


class FilteredCropItem(BaseModel):
    """Crop candidate after running Scarcity Scoring then Natural-Cycle Filter."""

    item: str
    market: str
    scarcity_score: float
    scarcity_flag: bool
    scarcity_reason: str
    eligibility: str
    filter_reason: str
    growing_duration_days: str
    seasons: list[str]
    source_urls: list[str]


class FarmerProfileRead(BaseModel):
    """Registered farmer profile (SIMULATED)."""

    id: int
    name: str
    district: str
    land_extent_acres: float
    irrigation_type: str
    past_crops: str
    is_simulated: int
    model_config = ConfigDict(from_attributes=True)


class FarmerRecommendationRead(BaseModel):
    """Ranked non-mandatory crop suggestion for one farmer."""

    rank: int
    crop_name: str
    market: str
    scarcity_score: float
    match_score: float
    growing_duration_days: str
    non_mandatory: bool
    reason: str
    mock_sms_text: str
    source_urls: list[str]
    is_simulated: int


class FarmerAdvisoryResponse(BaseModel):
    """Advisory response combining farmer profile with 2-3 ranked suggestions."""

    farmer: FarmerProfileRead
    target_month: int
    recommendations: list[FarmerRecommendationRead]


class PlantingOutcomeCreate(BaseModel):
    """Payload to log what a farmer actually planted and harvested."""

    farmer_id: int
    planted_crop: str = Field(..., min_length=1, max_length=120)
    planted_date: str = Field(..., min_length=4, max_length=40)
    actual_yield_kg: float | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=400)
    advisory_id: int | None = None
    is_simulated: int = Field(default=1, ge=0, le=1)

    @field_validator("planted_crop", "planted_date")
    @classmethod
    def _strip_required(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("must not be blank")
        return cleaned


class PlantingOutcomeRead(PlantingOutcomeCreate):
    """Logged planting outcome returned by the API."""

    id: int
    model_config = ConfigDict(from_attributes=True)


class AnonymisedDemandSignalRead(BaseModel):
    """Product-level anonymised retail depletion signal sent from Component A to B."""

    item: str
    sensor_count: int
    avg_depletion_rate_g_per_hr: float
    expected_sales_rate_g_per_hr: float
    demand_ratio: float
    demand_boost_pts: float
    label: str
    is_simulated: int


class OwnerLoginRequest(BaseModel):
    """Credentials submitted by a store owner to obtain a session token."""

    username: str = Field(..., min_length=2, max_length=60)
    password: str = Field(..., min_length=4, max_length=120)


class OwnerAccountCreate(BaseModel):
    """Payload to register an additional store owner account (hashed on save)."""

    username: str = Field(..., min_length=2, max_length=60)
    full_name: str = Field(..., min_length=2, max_length=120)
    password: str = Field(..., min_length=6, max_length=120)


class OwnerProfileRead(BaseModel):
    """Public owner profile returned after authentication (never includes password hash)."""

    id: int
    username: str
    full_name: str
    role: str
    is_simulated: int
    model_config = ConfigDict(from_attributes=True)


class OwnerLoginResponse(BaseModel):
    """Signed bearer token and authenticated owner details."""

    access_token: str
    token_type: str = "bearer"
    owner: OwnerProfileRead

