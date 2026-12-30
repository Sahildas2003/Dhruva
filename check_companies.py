from concurrent.futures import ThreadPoolExecutor
from companies import COMPANIES
from job_search import fetch_company_jobs

print(f"Checking {len(COMPANIES)} companies... (10-30 seconds)\n")

with ThreadPoolExecutor(max_workers=8) as pool:
    answers = list(pool.map(fetch_company_jobs, COMPANIES))

working = 0
for company, jobs, error in answers:
    if error:
        print("❌", error)
    else:
        print(f"✅ {company['name']} ({company['board']}): {len(jobs)} jobs")
        working = working + 1

print(f"\n{working} of {len(COMPANIES)} companies work.")