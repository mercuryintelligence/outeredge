#!/usr/bin/env python3
"""Pure evaluator for an assisted-session monitor (monitoring.v1).

No I/O, no network, no scheduling. The caller owns the clock, the reads and the timers:
it passes `now` and one observation per pass, and gets back the next state plus alerts.
Python 3.9+, standard library only.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from zoneinfo import ZoneInfo

DEFAULT_MAX_AGE_SECONDS = 900
CLOSED = ("stopped", "expired", "failed")


def parse_utc(text):
    """Parse 'YYYY-MM-DDTHH:MM:SSZ' to an aware UTC datetime."""
    return datetime.strptime(text, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def fmt_utc(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def resolve_window(zone, local_date, start_hhmm, end_hhmm):
    """Resolve a wall-clock window (e.g. 16:00-17:00 on 2026-12-22 Europe/Rome) to UTC.

    The end is exclusive. A wall-clock time that does not exist (spring forward) or is
    ambiguous (autumn fall back) raises ValueError instead of guessing.
    Returns (start_utc, end_exclusive_utc) as 'YYYY-MM-DDTHH:MM:SSZ' strings.
    """
    tz = ZoneInfo(zone)
    day = datetime.strptime(local_date, "%Y-%m-%d")

    def to_utc(hhmm):
        hour, minute = (int(part) for part in hhmm.split(":"))
        naive = day.replace(hour=hour, minute=minute)
        first = naive.replace(tzinfo=tz, fold=0)
        second = naive.replace(tzinfo=tz, fold=1)
        if first.utcoffset() != second.utcoffset():
            raise ValueError(f"{local_date} {hhmm} is ambiguous in {zone}")
        as_utc = first.astimezone(timezone.utc)
        if as_utc.astimezone(tz).replace(tzinfo=None) != naive:
            raise ValueError(f"{local_date} {hhmm} does not exist in {zone}")
        return as_utc

    start, end = to_utc(start_hhmm), to_utc(end_hhmm)
    if end <= start:
        raise ValueError("window end must be after its start")
    return fmt_utc(start), fmt_utc(end)


def move_reaches(value, reference, fraction):
    """True when |value - reference| / reference >= fraction, compared exactly (inclusive)."""
    value, reference, fraction = Decimal(str(value)), Decimal(str(reference)), Decimal(str(fraction))
    return abs(value - reference) >= fraction * reference


def may_read(state, now):
    """Return (allowed, reason). Call before every read, retries included."""
    if state["state"] != "active":
        return False, "not_active"
    if now < parse_utc(state["start_utc"]):
        return False, "before_window"
    if now >= parse_utc(state["end_exclusive_utc"]):
        return False, "window_ended"
    budget = state["budget"]
    if budget["passes_used"] >= budget["max_passes"] or budget["calls_used"] >= budget["max_calls"]:
        return False, "budget_exhausted"
    eligible = state.get("next_eligible_utc")
    if eligible and now < parse_utc(eligible):
        return False, "backoff"
    return True, "ok"


def activate(state, now):
    """proposed -> active, only after the client confirmed the registration. Returns (state, alerts)."""
    if state["state"] != "proposed":
        raise ValueError(f"cannot activate from {state['state']}")
    new = deepcopy(state)
    new["state"] = "active"
    new.setdefault("armed", True)
    new.setdefault("suspended", None)
    return _close_if_over(new, now)


def pause(state):
    if state["state"] != "active":
        raise ValueError(f"cannot pause from {state['state']}")
    new = deepcopy(state)
    new["state"] = "paused"
    return new


def resume(state, now):
    """paused -> active only while the mandate (window and budget) is still valid; else it closes."""
    if state["state"] != "paused":
        raise ValueError(f"cannot resume from {state['state']}")
    new = deepcopy(state)
    new["state"] = "active"
    new, alerts = _close_if_over(new, now)
    return new, alerts


def stop(state, reason="stopped"):
    """Any non-closed state -> stopped (user stop) or failed."""
    if state["state"] in CLOSED:
        return deepcopy(state), []
    new = deepcopy(state)
    new["state"] = "failed" if reason == "failed" else "stopped"
    new["closed_reason"] = "failed" if reason == "failed" else "stopped"
    return new, [_closed_alert(new, reason)]


def evaluate(state, observation, now):
    """Return (new_state, alerts). `state` is never mutated.

    observation is None for a tick without a read, otherwise a dict:
      {"value": number|None, "as_of": utc str|None, "id": str, "contract": str, "trade_date": str,
       "complete": bool (default True), "calls": int (default 1), "error": str, "retry_after_seconds": int}
    Alerts are dicts with a "code": threshold_crossed, comparison_suspended, closed.
    """
    new = deepcopy(state)
    alerts = []
    new, closing = _close_if_over(new, now)
    if closing or observation is None:
        return new, closing
    allowed, reason = may_read(new, now)
    if not allowed:
        return new, alerts

    budget = new["budget"]
    budget["passes_used"] += 1
    budget["calls_used"] += int(observation.get("calls", 1))
    new.setdefault("armed", True)
    new.setdefault("suspended", None)

    problem = _observation_problem(new, observation, now)
    if observation.get("error"):
        wait = observation.get("retry_after_seconds")
        if wait:
            new["next_eligible_utc"] = fmt_utc(now + timedelta(seconds=int(wait)))
            if now + timedelta(seconds=int(wait)) >= parse_utc(new["end_exclusive_utc"]):
                new["state"], new["closed_reason"] = "expired", "end_time"
                return new, [_closed_alert(new, "end_time")]
    if problem:
        _suspend(new, problem, now, alerts)
    elif _is_duplicate(new, observation):
        new["suspended"] = None
    else:
        was_suspended = new["suspended"] is not None
        new["suspended"] = None
        _compare(new, observation, now, alerts, was_suspended)
        new["last_verified"] = {"as_of": observation["as_of"], "id": str(observation.get("id", "")), "value": observation["value"]}
        if "cursor" in observation:
            new["last_verified"]["cursor"] = str(observation["cursor"])
    new, closing = _close_if_over(new, now)
    return new, alerts + closing


def _observation_problem(state, obs, now):
    if obs.get("error"):
        return f"read_error:{obs['error']}"
    if obs.get("complete") is False:
        return "incomplete_page"
    value, as_of = obs.get("value"), obs.get("as_of")
    if value is None or as_of is None:
        return "missing_data"
    ref = state["reference"]
    max_age = state["trigger"].get("max_age_seconds", DEFAULT_MAX_AGE_SECONDS)
    if (now - parse_utc(as_of)).total_seconds() > max_age:
        return "stale_data"
    last = state["last_verified"].get("as_of")
    if last and parse_utc(as_of) < parse_utc(last):
        return "out_of_order"
    if ref.get("contract") and obs.get("contract") != ref["contract"]:
        return "contract_changed"
    if ref.get("trade_date") and obs.get("trade_date") and obs["trade_date"] != ref["trade_date"]:
        return "reference_review"
    return None


def _suspend(state, reason, now, alerts):
    if state.get("suspended") != reason:
        alerts.append({"code": "comparison_suspended", "reason": reason, "at": fmt_utc(now)})
    state["suspended"] = reason


def _is_duplicate(state, obs):
    last = state["last_verified"]
    return bool(last) and last.get("as_of") == obs["as_of"] and last.get("id", "") == str(obs.get("id", ""))


def _compare(state, obs, now, alerts, after_gap):
    outside = move_reaches(obs["value"], state["reference"]["value"], state["trigger"]["absolute_return_fraction"])
    if not outside:
        state["armed"] = True
        return
    if not state["armed"]:
        return
    state["armed"] = False
    last = state["last_notification_utc"]
    if last and (now - parse_utc(last)).total_seconds() < state["trigger"]["cooldown_seconds"]:
        return
    state["last_notification_utc"] = fmt_utc(now)
    alert = {"code": "threshold_crossed", "instrument": state["instrument"], "value": obs["value"],
             "reference": state["reference"]["value"], "as_of": obs["as_of"], "at": fmt_utc(now)}
    if after_gap:
        alert["after_gap"] = True
    alerts.append(alert)


def _close_if_over(state, now):
    if state["state"] != "active":
        return state, []
    reason = None
    if now >= parse_utc(state["end_exclusive_utc"]):
        reason = "end_time"
    else:
        budget = state["budget"]
        if budget["passes_used"] >= budget["max_passes"] or budget["calls_used"] >= budget["max_calls"]:
            reason = "budget"
    if reason is None:
        return state, []
    state["state"], state["closed_reason"] = "expired", reason
    return state, [_closed_alert(state, reason)]


def _closed_alert(state, reason):
    return {"code": "closed", "reason": reason, "passes_used": state["budget"]["passes_used"],
            "calls_used": state["budget"]["calls_used"], "cancel_schedule": True}
