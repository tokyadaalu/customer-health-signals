"""Run the SQL models (dbt-style, in file order), test them, and push health signals to CRM / Slack.

Dry-run by default. Set HUBSPOT_TOKEN and SLACK_WEBHOOK_URL to go live.
"""
import csv
import os
import sqlite3
import sys
from pathlib import Path

import requests

HERE = Path(__file__).parent
AS_OF = "2026-12-30"


def load_csv(con, table, path):
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0])
    con.execute(f"create table {table} ({', '.join(cols)})")
    con.executemany(f"insert into {table} values ({', '.join('?' * len(cols))})", [tuple(r.values()) for r in rows])


def build(db=":memory:"):
    con = sqlite3.connect(db)
    con.row_factory = sqlite3.Row
    load_csv(con, "raw_accounts", HERE / "data" / "accounts.csv")
    load_csv(con, "raw_events", HERE / "data" / "events.csv")
    for m in sorted((HERE / "models").glob("*.sql")):
        con.execute(m.read_text(), {"as_of": AS_OF} if ":as_of" in m.read_text() else {})
        print(f"built {m.stem}")
    return con


def data_tests(con):
    checks = {
        "account_health.account_id unique": "select count(*) - count(distinct account_id) from account_health",
        "account_health.health_score in 0..100": "select count(*) from account_health where health_score not between 0 and 100",
        "every account has a status": "select count(*) from account_health where status is null",
        "no accounts lost in modelling": "select (select count(*) from raw_accounts) - (select count(*) from account_health)",
    }
    failed = 0
    for name, sql in checks.items():
        bad = con.execute(sql).fetchone()[0]
        print(f"  test {'PASS' if bad == 0 else 'FAIL'}: {name}")
        failed += bad != 0
    if failed:
        sys.exit(f"{failed} data test(s) failed")


def push_crm(rows):
    token = os.getenv("HUBSPOT_TOKEN")
    if not token:
        print(f"[dry-run] HubSpot: would update health_score/status on {len(rows)} companies")
        return
    inputs = [{"idProperty": "name", "id": r["account_name"],
               "properties": {"health_score": r["health_score"], "health_status": r["status"], "next_action": r["next_action"]}}
              for r in rows]
    r = requests.post("https://api.hubapi.com/crm/v3/objects/companies/batch/upsert", timeout=30,
                      headers={"Authorization": f"Bearer {token}"}, json={"inputs": inputs})
    print("HubSpot:", r.status_code)


def alert(r):
    icon = ":rotating_light:" if r["status"] == "at_risk" else ":chart_with_upwards_trend:"
    text = (f"{icon} {r['account_name']} ({r['owner']}): {r['next_action']} | health {r['health_score']:.0f}/100, "
            f"usage trend x{r['usage_trend']}, {r['avg_dau_14d']:.0f}/{r['seats']} seats active daily, "
            f"renewal in {r['days_to_renewal']} days (${r['arr_usd']:,} ARR)")
    hook = os.getenv("SLACK_WEBHOOK_URL")
    if hook:
        requests.post(hook, json={"text": text}, timeout=15)
    else:
        print("[dry-run] Slack:", text)


def main():
    if not (HERE / "data" / "events.csv").exists():
        import generate_events
        generate_events.main()
    con = build()
    data_tests(con)
    rows = [dict(r) for r in con.execute("select * from account_health order by health_score")]
    for r in rows:
        r["arr_usd"] = int(r["arr_usd"])
    (HERE / "output").mkdir(exist_ok=True)
    with open(HERE / "output" / "account_health.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader(); w.writerows(rows)
    print(f"\n{'account':18} {'score':>5} {'trend':>6} {'adopt':>6} {'renew':>6}  status   next action")
    for r in rows:
        print(f"{r['account_name']:18} {r['health_score']:5.0f} {r['usage_trend']:6} {r['seat_adoption']:6} "
              f"{r['days_to_renewal']:6}  {r['status']:8} {r['next_action']}")
    push_crm(rows)
    for r in rows:
        if r["status"] != "healthy":
            alert(r)
    return rows


if __name__ == "__main__":
    main()

