# job-feed-starter (practice repo for a hiring task)

A small Python job feed. `jobfeed/feed.py` cleans `data/jobs.json` (325 fictional posts) into a fresher-only feed.
Run the tests: `pip install pytest && pytest -q`. Three tests fail today. See `ISSUE.md`.

## Run

    pip install -r requirements.txt
    pytest -q
    uvicorn app:app --reload        # then open http://127.0.0.1:8000/jobs?city=Pune&q=analyst
    python -m http.server -d frontend 5500   # frontend at http://127.0.0.1:5500
