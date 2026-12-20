"""Exact attendance margin calculation logic and input validation."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction
import math
from typing import Any

DEFAULT_TARGET = 75.0
MAX_CLASSES = 10_000
MAX_SUBJECTS = 50
MAX_NAME_LEN = 80


@dataclass(frozen=True)
class AttendanceInput:
    attended: int
    total: int
    target: float
    subject: str = ""


def _parse_int(value: Any, field: str, errors: dict[str, str], min_val: int = 0, max_val: int = MAX_CLASSES) -> int | None:
    if value is None or value == "":
        errors[field] = f"{field.replace('_', ' ').capitalize()} is required."
        return None
    if isinstance(value, bool):
        errors[field] = f"{field.replace('_', ' ').capitalize()} must be a whole number."
        return None
    try:
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                errors[field] = f"{field.replace('_', ' ').capitalize()} is required."
                return None
            num = float(stripped)
        else:
            num = float(value)
    except (TypeError, ValueError):
        errors[field] = f"{field.replace('_', ' ').capitalize()} must be a valid number."
        return None

    if not math.isfinite(num) or not num.is_integer():
        errors[field] = f"{field.replace('_', ' ').capitalize()} must be a whole number."
        return None

    iv = int(num)
    if iv < min_val:
        errors[field] = f"{field.replace('_', ' ').capitalize()} cannot be less than {min_val}."
        return None
    if iv > max_val:
        errors[field] = f"{field.replace('_', ' ').capitalize()} cannot exceed {max_val}."
        return None
    return iv


def _parse_target(value: Any, errors: dict[str, str]) -> float | None:
    if value is None or value == "":
        return DEFAULT_TARGET
    if isinstance(value, bool):
        errors["target"] = "Target percentage must be a number between 1 and 100."
        return None
    try:
        num = float(str(value).strip()) if isinstance(value, str) else float(value)
    except (TypeError, ValueError):
        errors["target"] = "Target percentage must be a valid number."
        return None

    if not math.isfinite(num) or num < 1 or num > 100:
        errors["target"] = "Target percentage must be between 1 and 100."
        return None
    return round(num, 2)


def validate_attendance_payload(payload: Any) -> tuple[AttendanceInput | None, dict[str, str]]:
    """Validate single-subject calculation request payload."""
    if not isinstance(payload, dict):
        return None, {"form": "Request body must be a JSON object."}

    errors: dict[str, str] = {}
    attended = _parse_int(payload.get("attended"), "attended", errors)
    total = _parse_int(payload.get("total"), "total", errors)
    target = _parse_target(payload.get("target"), errors)

    raw_subject = payload.get("subject", "")
    subject = str(raw_subject).strip() if raw_subject is not None else ""
    if len(subject) > MAX_NAME_LEN:
        errors["subject"] = f"Subject name cannot exceed {MAX_NAME_LEN} characters."

    if attended is not None and total is not None and attended > total:
        errors["attended"] = "Attended classes cannot be greater than total classes conducted."

    if errors or attended is None or total is None or target is None:
        return None, errors

    return AttendanceInput(attended=attended, total=total, target=target, subject=subject), {}


def calculate_margin(attended: int, total: int, target: float = DEFAULT_TARGET, subject: str = "") -> dict[str, Any]:
    """Calculate exact attendance percentage, bunk margin, recovery classes, and advice.

    Uses rational arithmetic (fractions.Fraction) to prevent floating-point boundary errors
    such as treating 75.00% as below 75%.
    """
    t = Fraction(str(target)) / 100
    missed = total - attended

    if total == 0:
        return {
            "subject": subject,
            "attended": 0,
            "total": 0,
            "missed": 0,
            "target": target,
            "percentage": 0.0,
            "gap": 0.0,
            "meets_target": False,
            "impossible": False,
            "status": "neutral",
            "status_label": "No Classes Yet",
            "can_miss": 0,
            "must_attend": 0,
            "headline": "Enter classes to calculate",
            "advice": "Add total conducted classes and attended classes to see your exact margin.",
            "projections": {
                "attend_next": [{"n": n, "attended": n, "total": n, "percentage": 100.0} for n in (1, 2, 3, 5)],
                "miss_next": [{"n": n, "attended": 0, "total": n, "percentage": 0.0} for n in (1, 2, 3, 5)],
            },
        }

    ratio = Fraction(attended, total)
    percentage = round(float(ratio * 100), 2)
    gap = round(percentage - target, 2)
    meets_target = ratio >= t
    impossible = False
    can_miss = 0
    must_attend: int | None = 0

    if meets_target:
        if t == 1:
            can_miss = 0
        else:
            can_miss = max(0, math.floor((attended - t * total) / t))
        if can_miss >= 5:
            status = "safe"
            status_label = "Safe Buffer"
        elif can_miss >= 1:
            status = "ontrack"
            status_label = "On Track"
        else:
            status = "warning"
            status_label = "Right on Edge"

        if can_miss == 0:
            headline = "Don't miss the next class"
            advice = (
                f"You meet the {target:g}% target, but missing even 1 upcoming class will drop you below it."
                if t < 1
                else "A 100% target leaves zero room to miss any class."
            )
        else:
            noun = "class" if can_miss == 1 else "classes"
            headline = f"You can miss {can_miss} {noun}"
            after_skip = round((attended / (total + can_miss)) * 100, 2)
            advice = (
                f"You can safely skip the next {can_miss} {noun} and stay at {after_skip:.2f}% "
                f"(above or equal to your {target:g}% target)."
            )
    else:
        if t == 1:
            impossible = True
            must_attend = None
            status = "critical"
            status_label = "Unreachable"
            headline = "100% cannot be reached"
            advice = "Because at least 1 class was already missed, reaching 100% attendance is no longer possible."
        else:
            must_attend = max(1, math.ceil((t * total - attended) / (1 - t)))
            status = "critical" if (target - percentage) >= 10 else "warning"
            status_label = "Below Target" if status == "critical" else "Needs Catch-Up"
            noun = "class" if must_attend == 1 else "classes"
            headline = f"Attend next {must_attend} {noun}"
            after_attend = round(((attended + must_attend) / (total + must_attend)) * 100, 2)
            advice = (
                f"Attend the next {must_attend} consecutive {noun} without skipping to reach "
                f"{after_attend:.2f}% and hit your {target:g}% target."
            )

    steps = (1, 2, 3, 5, 10)
    projections = {
        "attend_next": [
            {
                "n": n,
                "attended": attended + n,
                "total": total + n,
                "percentage": round(((attended + n) / (total + n)) * 100, 2),
                "meets_target": Fraction(attended + n, total + n) >= t,
            }
            for n in steps
        ],
        "miss_next": [
            {
                "n": n,
                "attended": attended,
                "total": total + n,
                "percentage": round((attended / (total + n)) * 100, 2),
                "meets_target": Fraction(attended, total + n) >= t,
            }
            for n in steps
        ],
    }

    return {
        "subject": subject,
        "attended": attended,
        "total": total,
        "missed": missed,
        "target": target,
        "percentage": percentage,
        "gap": gap,
        "meets_target": meets_target,
        "impossible": impossible,
        "status": status,
        "status_label": status_label,
        "can_miss": can_miss,
        "must_attend": must_attend,
        "headline": headline,
        "advice": advice,
        "projections": projections,
    }


def calculate_summary(subjects: Any) -> tuple[dict[str, Any] | None, dict[str, str]]:
    """Validate and aggregate attendance metrics across multiple subjects."""
    if not isinstance(subjects, list):
        return None, {"subjects": "Subjects must be a list."}
    if len(subjects) > MAX_SUBJECTS:
        return None, {"subjects": f"Cannot summarize more than {MAX_SUBJECTS} subjects at once."}

    results: list[dict[str, Any]] = []
    total_attended = 0
    total_conducted = 0
    safe_count = 0
    risk_count = 0

    for idx, item in enumerate(subjects):
        parsed, errors = validate_attendance_payload(item)
        if errors or parsed is None:
            first_msg = next(iter(errors.values()))
            return None, {f"subjects[{idx}]": f"Subject #{idx + 1}: {first_msg}"}
        res = calculate_margin(parsed.attended, parsed.total, parsed.target, parsed.subject or f"Subject {idx + 1}")
        results.append(res)
        total_attended += parsed.attended
        total_conducted += parsed.total
        if parsed.total > 0:
            if res["meets_target"]:
                safe_count += 1
            else:
                risk_count += 1

    overall_pct = round((total_attended / total_conducted) * 100, 2) if total_conducted > 0 else 0.0
    overall_margin = calculate_margin(total_attended, total_conducted, DEFAULT_TARGET, "Overall Semester")

    return (
        {
            "overall": {
                "attended": total_attended,
                "total": total_conducted,
                "missed": total_conducted - total_attended,
                "percentage": overall_pct,
                "subject_count": len(results),
                "safe_count": safe_count,
                "risk_count": risk_count,
                "status": overall_margin["status"],
                "status_label": overall_margin["status_label"],
            },
            "subjects": results,
        },
        {},
    )


def get_sample_subjects() -> list[dict[str, Any]]:
    """Return realistic sample semester subjects for instant exploration."""
    return [
        {"subject": "Data Structures & Algorithms", "attended": 34, "total": 40, "target": 75},
        {"subject": "Database Management Systems", "attended": 26, "total": 36, "target": 75},
        {"subject": "Operating Systems", "attended": 29, "total": 32, "target": 75},
        {"subject": "Computer Networks", "attended": 18, "total": 26, "target": 75},
        {"subject": "Web Application Development", "attended": 22, "total": 24, "target": 80},
    ]
