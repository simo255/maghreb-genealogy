"""Generic linear chronological calibration for sequential archive registers.

Estimates an entry number from a date, or a date from an entry number, using
dated anchor milestones from the same register or requisition counter. Outputs
are search leads only and never establish record existence or identity.
"""

import datetime as dt
import statistics

DAYS_PER_MONTH = 30.4375


def _parse_anchors(anchors):
    if not isinstance(anchors, list) or len(anchors) < 2:
        raise ValueError("Provide at least two dated anchor entries")
    parsed = []
    for item in anchors:
        if not isinstance(item, dict) or "date" not in item or "number" not in item:
            raise ValueError("Each anchor requires 'date' (YYYY-MM-DD) and 'number'")
        when = dt.date.fromisoformat(str(item["date"]))
        num = float(item["number"])
        note = str(item.get("note", ""))
        parsed.append((when, num, note))
    parsed.sort(key=lambda x: (x[0], x[1]))
    if len({x[0] for x in parsed}) < 2:
        raise ValueError("Anchors must span at least two distinct dates")
    return parsed


def _segment_rates(parsed):
    segments = []
    for (d1, n1, note1), (d2, n2, note2) in zip(parsed, parsed[1:]):
        days = (d2 - d1).days
        if days <= 0:
            continue
        rate = (n2 - n1) / (days / DAYS_PER_MONTH)
        segments.append(
            dict(
                start_date=str(d1),
                start_number=n1,
                end_date=str(d2),
                end_number=n2,
                days=days,
                delta_entries=n2 - n1,
                rate_per_month=round(rate, 2),
                start_note=note1,
                end_note=note2,
            )
        )
    return segments


def detect_jumps(anchors, ratio_threshold=3.0):
    """Flag non-monotonic numbering or segments deviating strongly from the median rate."""
    parsed = _parse_anchors(anchors)
    segments = _segment_rates(parsed)
    positive = [s["rate_per_month"] for s in segments if s["rate_per_month"] > 0]
    median = statistics.median(positive) if positive else None
    jumps = []
    for seg in segments:
        if seg["delta_entries"] <= 0:
            jumps.append(dict(seg, reason="non-monotonic numbering"))
        elif median and (
            seg["rate_per_month"] > median * ratio_threshold
            or seg["rate_per_month"] < median / ratio_threshold
        ):
            jumps.append(
                dict(
                    seg,
                    reason=f"rate shift vs median ({median:.2f}/month)",
                )
            )
    return dict(
        median_rate_per_month=round(median, 2) if median is not None else None,
        segments=segments,
        jumps=jumps,
    )


def _pair_for_date(parsed, target):
    for a, b in zip(parsed, parsed[1:]):
        if a[0] <= target <= b[0]:
            return a, b, "interpolation"
    if target < parsed[0][0]:
        return parsed[0], parsed[1], "extrapolation"
    return parsed[-2], parsed[-1], "extrapolation"


def _pair_for_number(parsed, target):
    for a, b in zip(parsed, parsed[1:]):
        lo, hi = min(a[1], b[1]), max(a[1], b[1])
        if lo <= target <= hi:
            return a, b, "interpolation"
    if target < parsed[0][1]:
        return parsed[0], parsed[1], "extrapolation"
    return parsed[-2], parsed[-1], "extrapolation"


def estimate_number(anchors, target_date):
    """Estimate a register number for target_date (YYYY-MM-DD)."""
    parsed = _parse_anchors(anchors)
    target = dt.date.fromisoformat(str(target_date))
    for when, num, note in parsed:
        if when == target:
            return dict(
                mode="exact",
                target_date=str(target),
                estimated_number=num,
                flanking=[dict(date=str(when), number=num, note=note)],
                warning="Exact anchor date; verify against the original register.",
            )
    (d1, n1, note1), (d2, n2, note2), mode = _pair_for_date(parsed, target)
    days = (d2 - d1).days
    rate_per_day = (n2 - n1) / days
    est = n1 + rate_per_day * (target - d1).days
    return dict(
        mode=mode,
        target_date=str(target),
        estimated_number=round(est, 1),
        rate_per_month=round(rate_per_day * DAYS_PER_MONTH, 2),
        flanking=[
            dict(date=str(d1), number=n1, note=note1),
            dict(date=str(d2), number=n2, note=note2),
        ],
        warning=(
            "Search lead only. Verify numbering resets, volume breaks and OCR digits on the original."
            if mode == "interpolation"
            else "Extrapolation outside anchor range carries higher uncertainty; add closer anchors."
        ),
    )


def estimate_date(anchors, target_number):
    """Estimate a calendar date for a sequential register number."""
    parsed = _parse_anchors(anchors)
    target = float(target_number)
    for when, num, note in parsed:
        if num == target:
            return dict(
                mode="exact",
                target_number=target,
                estimated_date=str(when),
                flanking=[dict(date=str(when), number=num, note=note)],
                warning="Exact anchor number; verify against the original register.",
            )
    (d1, n1, note1), (d2, n2, note2), mode = _pair_for_number(parsed, target)
    if n2 == n1:
        raise ValueError("Flanking anchors have identical numbers; cannot interpolate")
    frac = (target - n1) / (n2 - n1)
    days_offset = round(frac * (d2 - d1).days)
    est = d1 + dt.timedelta(days=days_offset)
    rate_per_month = (n2 - n1) / ((d2 - d1).days / DAYS_PER_MONTH)
    return dict(
        mode=mode,
        target_number=target,
        estimated_date=str(est),
        rate_per_month=round(rate_per_month, 2),
        flanking=[
            dict(date=str(d1), number=n1, note=note1),
            dict(date=str(d2), number=n2, note=note2),
        ],
        warning=(
            "Search lead only. Verify publication lag and OCR digits on the original."
            if mode == "interpolation"
            else "Extrapolation outside anchor range carries higher uncertainty; add closer anchors."
        ),
    )
