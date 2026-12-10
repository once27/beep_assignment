"""Tests for Phase 2 search() logic and the FastAPI GET /jobs endpoint."""
import json

import pytest

pytest.importorskip("fastapi", reason="pip install -r requirements.txt")
pytest.importorskip("httpx", reason="pip install -r requirements.txt")
from fastapi.testclient import TestClient

import app as app_module
from jobfeed.feed import is_fresher, load, search


SAMPLE_JOBS = [
    {
        "title": "Junior Data Analyst",
        "company": "Acme Analytics",
        "city": "pune",
        "experience": "0-2 yrs",
        "posted_on": "2025-02-10",
        "url": "https://example.com/jobs/1?utm_source=linkedin",
    },
    {
        "title": "Junior Data Analyst",
        "company": "Acme Analytics",
        "city": "Pune",
        "experience": "0-2 yrs",
        "posted_on": "2025-02-10",
        "url": "https://example.com/jobs/1/",
    },
    {
        "title": "Senior Data Analyst",
        "company": "Acme Analytics",
        "city": "Pune",
        "experience": "4-6 yrs",
        "posted_on": "2025-02-20",
        "url": "https://example.com/jobs/2",
    },
    {
        "title": "Backend Engineer (Intern)",
        "company": "CloudNine",
        "city": "bangalore",
        "experience": "Internship",
        "posted_on": "2025-02-18",
        "url": "https://example.com/jobs/3",
    },
    {
        "title": "Business Analyst",
        "company": "FinCorp",
        "city": "delhi",
        "experience": "1-3 years",
        "posted_on": "2025-02-15",
        "url": "https://example.com/jobs/4",
    },
    {
        "title": "QA Engineer",
        "company": "TestWorks",
        "city": "gurgaon",
        "experience": "Fresher",
        "url": "https://example.com/jobs/5",
    },
    {
        "title": "Product Analyst",
        "company": "BayTech",
        "city": "navi mumbai",
        "experience": "2-4 yrs",
        "posted_on": "2025-02-25",
        "url": "https://example.com/jobs/6",
    },
]


def test_search_defaults_fresher_deduped_and_sorted_newest_first():
    results = search(SAMPLE_JOBS)
    assert len(results) == 4
    assert [j["posted_on"] if "posted_on" in j else "" for j in results] == [
        "2025-02-18",
        "2025-02-15",
        "2025-02-10",
        "",
    ]
    assert {j["city"] for j in results} == {"Bengaluru", "New Delhi", "Pune", "Gurugram"}


def test_search_does_not_mutate_input_dicts():
    raw = [dict(SAMPLE_JOBS[3])]
    results = search(raw)
    assert results[0]["city"] == "Bengaluru"
    assert raw[0]["city"] == "bangalore"


def test_search_city_aliases_and_case_insensitivity():
    assert [j["city"] for j in search(SAMPLE_JOBS, city="Bangalore")] == ["Bengaluru"]
    assert [j["city"] for j in search(SAMPLE_JOBS, city="  bEnGaLuRu ")] == ["Bengaluru"]
    assert [j["city"] for j in search(SAMPLE_JOBS, city="delhi")] == ["New Delhi"]
    assert [j["city"] for j in search(SAMPLE_JOBS, city="GURGAON")] == ["Gurugram"]
    assert search(SAMPLE_JOBS, city="navi mumbai") == []
    mumbai_all = search(SAMPLE_JOBS, city="navi mumbai", fresher_only=False)
    assert len(mumbai_all) == 1
    assert mumbai_all[0]["city"] == "Mumbai"
    assert mumbai_all[0]["title"] == "Product Analyst"


def test_search_role_contains_and_whitespace_cleaning():
    analysts = search(SAMPLE_JOBS, role_contains="  aNaLySt ")
    assert [j["title"] for j in analysts] == ["Business Analyst", "Junior Data Analyst"]

    pune_analysts = search(SAMPLE_JOBS, city="PUNE", role_contains="analyst")
    assert len(pune_analysts) == 1
    assert pune_analysts[0]["title"] == "Junior Data Analyst"
    assert pune_analysts[0]["city"] == "Pune"


def test_search_blank_filters_act_as_no_filter():
    assert search(SAMPLE_JOBS, city="   ", role_contains="   ") == search(SAMPLE_JOBS)


def test_search_fresher_only_false_includes_senior_posts_sorted():
    results = search(SAMPLE_JOBS, city="pune", role_contains="analyst", fresher_only=False)
    assert [j["title"] for j in results] == ["Senior Data Analyst", "Junior Data Analyst"]
    assert [j["posted_on"] for j in results] == ["2025-02-20", "2025-02-10"]


def test_search_handles_missing_fields_safely():
    jobs = [
        {"experience": "Fresher", "posted_on": None},
        {"title": "Associate Dev", "city": "pune", "experience": "0-1 yr", "posted_on": "2025-01-01"},
    ]
    results = search(jobs)
    assert [j.get("title") for j in results] == ["Associate Dev", None]
    assert search(jobs, role_contains="dev")[0]["title"] == "Associate Dev"


def test_api_get_jobs_real_dataset_and_cwd_independence(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    client = TestClient(app_module.app)

    resp = client.get("/jobs")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) > 0
    assert all(is_fresher(j) for j in data)
    posted_dates = [j.get("posted_on") or "" for j in data]
    assert posted_dates == sorted(posted_dates, reverse=True)


def test_api_get_jobs_pune_analyst_on_real_dataset():
    client = TestClient(app_module.app)
    resp = client.get("/jobs", params={"city": "Pune", "q": "analyst"})
    assert resp.status_code == 200
    data = resp.json()
    expected = search(load(app_module.DATA_PATH), city="Pune", role_contains="analyst")
    assert data == expected
    assert all(j["city"] == "Pune" and "analyst" in j["title"].lower() for j in data)


def test_api_get_jobs_query_params_aliases_and_fresher_flag(tmp_path, monkeypatch):
    data_file = tmp_path / "jobs.json"
    data_file.write_text(json.dumps(SAMPLE_JOBS), encoding="utf-8")
    monkeypatch.setattr(app_module, "DATA_PATH", data_file)

    client = TestClient(app_module.app)

    resp = client.get("/jobs", params={"city": "bangalore"})
    assert resp.status_code == 200
    assert [j["city"] for j in resp.json()] == ["Bengaluru"]

    resp = client.get("/jobs", params={"city": "Pune", "q": "analyst"})
    assert resp.status_code == 200
    assert [j["title"] for j in resp.json()] == ["Junior Data Analyst"]

    resp = client.get("/jobs", params={"city": "Pune", "q": "analyst", "fresher_only": "false"})
    assert resp.status_code == 200
    assert [j["title"] for j in resp.json()] == ["Senior Data Analyst", "Junior Data Analyst"]


def test_api_cors_headers_for_get():
    client = TestClient(app_module.app)
    resp = client.get("/jobs", headers={"Origin": "http://localhost:3000"})
    assert resp.status_code == 200
    assert resp.headers.get("access-control-allow-origin") == "*"

    preflight = client.options(
        "/jobs",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers.get("access-control-allow-origin") == "*"
    assert "GET" in preflight.headers.get("access-control-allow-methods", "")
