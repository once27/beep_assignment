# Notes
- Broke: `min_years` took the last number, so "0-2 yrs" and "1-3 years" freshers were dropped.
- Broke: city aliases and duplicate detection were case-sensitive; tracking params made copies look unique.
- Changed: take the lowest number, normalize case/whitespace/city, dedupe on company+title+city or cleaned URL.
- Added: `search()` and `GET /jobs?city=&q=` (FastAPI), plus a mobile-first static page in `frontend/`.
- Threw away: dedupe-then-filter order. A senior post could hide a fresher one (164 jobs before, 176 now).
- Limit: the page reads a pre-built copy of the feed and repeats the filter logic in JS; it does not call the API.
- Limit: not deployed yet.
