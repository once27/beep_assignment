"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}
_TRACKING_PARAMS = {"ref", "fbclid", "gclid", "mc_cid", "mc_eid", "msclkid", "yclid", "igshid"}


def _clean_text(value):
    """Strip leading/trailing whitespace and collapse internal whitespace runs."""
    return " ".join((value or "").split())


def _is_tracking_param(name):
    """Return True if a query parameter is a known tracking parameter."""
    key = name.lower()
    return key.startswith("utm_") or key in _TRACKING_PARAMS


def _canonical_url(url):
    """Normalize a URL and strip tracking query parameters for deduplication."""
    raw = (url or "").strip()
    if not raw:
        return None
    parts = urlsplit(raw)
    filtered_query = sorted(
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not _is_tracking_param(k)
    )
    path = parts.path.rstrip("/") or "/"
    return urlunsplit((
        parts.scheme.lower(),
        parts.netloc.lower(),
        path,
        urlencode(filtered_query),
        parts.fragment,
    ))


def load(path="data/jobs.json"):
    with open(path) as f:
        return json.load(f)


def normalize_city(city):
    cleaned = _clean_text(city)
    return CITY_ALIASES.get(cleaned.lower(), cleaned.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = (experience or "").lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job.get("experience"))
    return y is not None and y <= 1


def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city, or canonical URL)."""
    seen_keys, seen_urls, out = set(), set(), []
    for j in jobs:
        k = (
            _clean_text(j.get("company")).lower(),
            _clean_text(j.get("title")).lower(),
            normalize_city(j.get("city", "")).lower(),
        )
        u = _canonical_url(j.get("url"))
        if k in seen_keys or (u is not None and u in seen_urls):
            continue
        seen_keys.add(k)
        if u is not None:
            seen_urls.add(u)
        out.append(j)
    return out


def fresher_feed(jobs):
    # Filter before deduping, so a senior post can't knock out a fresher post with the same key.
    return [dict(j, city=normalize_city(j.get("city"))) for j in dedupe([j for j in jobs if is_fresher(j)])]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Return deduplicated, city-normalized jobs filtered and sorted newest first."""
    target_city = normalize_city(city).lower() if _clean_text(city) else None
    target_role = _clean_text(role_contains).lower() if _clean_text(role_contains) else None

    results = []
    if fresher_only:
        jobs = [j for j in jobs if is_fresher(j)]
    for job in dedupe(jobs):
        normalized_city = normalize_city(job.get("city"))
        if target_city is not None and normalized_city.lower() != target_city:
            continue
        if target_role is not None and target_role not in _clean_text(job.get("title")).lower():
            continue
        results.append(dict(job, city=normalized_city))

    results.sort(key=lambda j: j.get("posted_on") or "", reverse=True)
    return results

