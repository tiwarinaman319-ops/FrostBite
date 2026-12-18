from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from typing import Any

PINCODE_RE = re.compile(r"^[1-9][0-9]{5}$")
ANDHERI_HUB_PINCODES = frozenset(
    {"400053", "400058", "400059", "400069", "400093", "400099", "400057", "400060"}
)


def calculate_delivery_eta(pincode: str | None) -> dict[str, Any]:
    """Compute cold-chain delivery ETA window and zone name from a 6-digit Indian pincode."""
    cleaned = re.sub(r"\s+", "", pincode.strip()) if isinstance(pincode, str) else ""
    if not PINCODE_RE.fullmatch(cleaned):
        min_minutes, max_minutes, zone = 15, 20, "Mumbai Express"
        cleaned = ""
    elif cleaned in ANDHERI_HUB_PINCODES:
        min_minutes, max_minutes, zone = 12, 16, "Andheri Hub Express"
    else:
        code_num = int(cleaned)
        if (400049 <= code_num <= 400079) or (400090 <= code_num <= 400104):
            min_minutes, max_minutes, zone = 18, 24, "Mumbai Express"
        elif 400001 <= code_num <= 400048:
            min_minutes, max_minutes, zone = 25, 35, "Mumbai City Cold-Chain"
        else:
            min_minutes, max_minutes, zone = 40, 55, "Extended Cold-Chain"

    return {
        "pincode": cleaned,
        "minMinutes": min_minutes,
        "maxMinutes": max_minutes,
        "zone": zone,
        "label": f"{min_minutes}–{max_minutes} mins · {zone}",
    }


def _build_milestones(eta_min: int, eta_max: int) -> list[dict[str, Any]]:
    preparing_min = max(1, round(eta_max * 0.25)) if eta_max >= 2 else 0
    dispatch_min = max(preparing_min + 1, round(eta_max * 0.55)) if eta_max >= 3 else eta_max
    dispatch_min = min(dispatch_min, eta_max)
    return [
        {
            "status": "confirmed",
            "label": "Order confirmed",
            "detail": "Received & routed to your nearest Mumbai cold-chain dark store.",
            "minutes": 0,
        },
        {
            "status": "preparing",
            "label": "Packing with dry ice (−18°C)",
            "detail": "Scoops sealed in insulated thermal pouches with dry-ice packs.",
            "minutes": preparing_min,
        },
        {
            "status": "out_for_delivery",
            "label": "Out for express delivery",
            "detail": "Frosty's cold-chain rider is on the way to your doorstep.",
            "minutes": dispatch_min,
        },
        {
            "status": "delivered",
            "label": f"Delivered in {eta_min}–{eta_max} mins",
            "detail": "Arrived frozen solid! Enjoy your scoops.",
            "minutes": eta_max,
        },
    ]


MILESTONES = _build_milestones(15, 20)


def _parse_dt(value: datetime | str) -> datetime:
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str):
        normalized = value.replace("Z", "+00:00")
        dt = datetime.fromisoformat(normalized)
    else:
        raise TypeError("Order date must be a valid date.")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _to_iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def add_business_days(value: datetime | str, business_days: int) -> datetime:
    result = _parse_dt(value)
    remaining = business_days
    while remaining > 0:
        result += timedelta(days=1)
        if result.weekday() < 5:  # Monday=0 .. Friday=4
            remaining -= 1
    return result


def get_order_tracking(
    created_at: datetime | str,
    now: datetime | str | None = None,
    status: str = "demo_confirmed",
    otp_verified: bool = False,
    delivered_at: datetime | str | None = None,
    eta_min: int = 15,
    eta_max: int = 20,
) -> dict[str, Any]:
    placed_at = _parse_dt(created_at)
    current_time = _parse_dt(now) if now is not None else datetime.now(timezone.utc)
    normalized_min = max(1, int(eta_min))
    normalized_max = max(normalized_min, int(eta_max))
    is_cancelled = status == "cancelled"
    is_delivered = not is_cancelled and bool(otp_verified)
    delivered_iso = _to_iso(_parse_dt(delivered_at)) if is_delivered and delivered_at else None

    milestones = _build_milestones(normalized_min, normalized_max)
    timeline = []
    for milestone in milestones:
        scheduled_at = placed_at + timedelta(minutes=milestone["minutes"])
        if is_cancelled:
            completed = False
        elif is_delivered:
            completed = True
        elif milestone["status"] == "delivered":
            completed = False
        else:
            completed = scheduled_at <= current_time

        milestone_scheduled = (
            delivered_iso
            if milestone["status"] == "delivered" and delivered_iso is not None
            else _to_iso(scheduled_at)
        )
        timeline.append(
            {
                "status": milestone["status"],
                "label": milestone["label"],
                "detail": milestone["detail"],
                "scheduledAt": milestone_scheduled,
                "completed": completed,
            }
        )

    estimated_start = _to_iso(placed_at + timedelta(minutes=normalized_min))
    estimated_end = _to_iso(placed_at + timedelta(minutes=normalized_max))

    if is_cancelled:
        return {
            "mode": "express",
            "status": "cancelled",
            "estimatedDeliveryStart": estimated_start,
            "estimatedDeliveryEnd": estimated_end,
            "estimateLabel": "Order cancelled · Stock restored",
            "timeline": timeline,
        }

    if is_delivered:
        return {
            "mode": "express",
            "status": "delivered",
            "estimatedDeliveryStart": estimated_start,
            "estimatedDeliveryEnd": estimated_end,
            "deliveredAt": delivered_iso,
            "estimateLabel": "Delivered · OTP Verified ✓",
            "timeline": timeline,
        }

    completed_items = [item for item in timeline if item["completed"]]
    current_milestone = completed_items[-1] if completed_items else timeline[0]

    return {
        "mode": "express",
        "status": current_milestone["status"],
        "estimatedDeliveryStart": estimated_start,
        "estimatedDeliveryEnd": estimated_end,
        "estimateLabel": f"Arriving in {normalized_min}–{normalized_max} mins · −18°C Dry-Ice Express",
        "timeline": timeline,
    }
