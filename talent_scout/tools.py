"""LangChain tools for fetching real job postings from public APIs."""

import os
import time
from typing import Any
import httpx
from langchain_core.tools import tool

from talent_scout.models import JobPosting

SUPPORTED_ADZUNA_COUNTRIES = {
    "us", "gb", "in", "ca", "au", "de", "fr", "nl", "sg", "nz", "za", "br", "mx", "pl", "at", "ch", "it", "es"
}


def _fetch_adzuna(
    query: str,
    location: str,
    country_code: str,
    results_per_page: int = 25,
    max_days_old: int = 30,
) -> list[dict[str, Any]]:
    """Fetch job postings from Adzuna API with basic retry on 429/5xx."""
    app_id = os.getenv("ADZUNA_APP_ID")
    app_key = os.getenv("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        return []

    cc = country_code.lower() if country_code.lower() in SUPPORTED_ADZUNA_COUNTRIES else "us"
    url = f"https://api.adzuna.com/v1/api/jobs/{cc}/search/1"
    params = {
        "app_id": app_id,
        "app_key": app_key,
        "results_per_page": min(max(results_per_page, 1), 50),
        "what": query,
        "where": location,
        "max_days_old": max_days_old,
        "content-type": "application/json",
    }

    for attempt in range(2):
        try:
            with httpx.Client(timeout=12.0) as client:
                resp = client.get(url, params=params)
                if resp.status_code == 429 and attempt == 0:
                    time.sleep(1.5)
                    continue
                resp.raise_for_status()
                data = resp.json()
                results = data.get("results", [])
                postings = []
                for item in results:
                    postings.append(
                        JobPosting(
                            id=f"adzuna:{item.get('id', '')}",
                            title=item.get("title", "").strip(),
                            company=(item.get("company") or {}).get("display_name", "Unknown"),
                            location=(item.get("location") or {}).get("display_name", location),
                            salary_min=item.get("salary_min"),
                            salary_max=item.get("salary_max"),
                            salary_currency="INR" if cc == "in" else ("GBP" if cc == "gb" else "USD"),
                            salary_period="annual",
                            description=(item.get("description") or "")[:1200],
                            created=item.get("created"),
                            url=item.get("redirect_url"),
                            source="adzuna",
                        ).model_dump()
                    )
                return postings
        except Exception:
            if attempt == 0:
                time.sleep(1.0)
                continue
            return []
    return []


def _fetch_arbeitnow(query: str, location: str, limit: int = 25) -> list[dict[str, Any]]:
    """Fallback public no-key jobs API (Arbeitnow)."""
    try:
        with httpx.Client(timeout=12.0) as client:
            resp = client.get("https://www.arbeitnow.com/api/job-board-api")
            resp.raise_for_status()
            jobs = resp.json().get("data", [])
            q_terms = [t.lower() for t in query.split() if len(t) > 2]
            loc_lower = location.lower()
            matched = []
            for item in jobs:
                title = item.get("title", "")
                desc = item.get("description", "")
                job_loc = item.get("location", "")
                haystack = f"{title} {desc}".lower()
                if q_terms and not any(t in haystack for t in q_terms):
                    continue
                if loc_lower and loc_lower not in ("remote", "anywhere") and loc_lower not in job_loc.lower():
                    # Keep if remote is true and user didn't strictly exclude it, or soft match
                    if not item.get("remote", False):
                        continue
                matched.append(
                    JobPosting(
                        id=f"arbeitnow:{item.get('slug', '')}",
                        title=title.strip(),
                        company=item.get("company_name", "Unknown"),
                        location=job_loc or ("Remote" if item.get("remote") else "Unknown"),
                        description=desc[:1200],
                        created=str(item.get("created_at", "")),
                        url=item.get("url"),
                        source="arbeitnow",
                    ).model_dump()
                )
                if len(matched) >= limit:
                    break
            return matched
    except Exception:
        return []


def _fetch_remotive(query: str, limit: int = 25) -> list[dict[str, Any]]:
    """Fallback public no-key remote jobs API (Remotive)."""
    try:
        with httpx.Client(timeout=12.0) as client:
            resp = client.get("https://remotive.com/api/remote-jobs", params={"search": query, "limit": limit})
            resp.raise_for_status()
            jobs = resp.json().get("jobs", [])
            postings = []
            for item in jobs[:limit]:
                postings.append(
                    JobPosting(
                        id=f"remotive:{item.get('id', '')}",
                        title=item.get("title", "").strip(),
                        company=item.get("company_name", "Unknown"),
                        location=item.get("candidate_required_location", "Remote"),
                        description=(item.get("description") or "")[:1200],
                        created=item.get("publication_date"),
                        url=item.get("url"),
                        source="remotive",
                    ).model_dump()
                )
            return postings
    except Exception:
        return []


@tool
def search_jobs_api(
    query: str,
    location: str = "",
    country_code: str = "us",
    max_days_old: int = 30,
    limit: int = 25,
) -> list[dict[str, Any]]:
    """Search real job postings from Adzuna (or public fallback APIs if Adzuna keys are unset).

    Args:
        query: Job title or keywords to search for (e.g. 'Data Analyst').
        location: City, state, or 'Remote'.
        country_code: 2-letter ISO country code for Adzuna (e.g. 'us', 'in', 'gb').
        max_days_old: Maximum age of postings in days.
        limit: Maximum number of postings to return (up to 50).
    """
    postings = _fetch_adzuna(
        query=query,
        location=location,
        country_code=country_code,
        results_per_page=limit,
        max_days_old=max_days_old,
    )
    if postings:
        return postings

    # Fallback to public no-key APIs if Adzuna is unconfigured or returned nothing
    fallback = _fetch_arbeitnow(query=query, location=location, limit=limit)
    if len(fallback) < 5:
        fallback.extend(_fetch_remotive(query=query, limit=limit - len(fallback)))
    return fallback
