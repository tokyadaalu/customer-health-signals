"""Generate synthetic product-usage events and an accounts table (deterministic, seed=7)."""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

HERE = Path(__file__).parent
TODAY = date(2026, 12, 30)
FEATURES = ["code_search", "impact_analysis", "change_plan", "auto_pr", "test_gen", "docs_qa"]
# name, seats, renewal_in_days, pattern
ACCOUNTS = [
    ("NordFreight AG", 40, 45, "declining"),
    ("GlobalParts Inc", 25, 200, "growing"),
    ("AutoWerk GmbH", 60, 75, "steady"),
    ("RetailMax", 15, 30, "collapsed"),
    ("EuroLogistics SA", 20, 150, "steady"),
    ("ChemCo plc", 30, 300, "growing"),
    ("TruckLine Corp", 50, 60, "declining"),
    ("Pacific Shipping", 10, 120, "low_adoption"),
]


def daily_users(pattern, seats, day_idx):  # day_idx 0..59, 59 = today
    base = seats * 0.6
    f = {"growing": 0.7 + day_idx / 59 * 0.6,
         "declining": 1.0 - day_idx / 59 * 0.6,
         "collapsed": 1.0 if day_idx < 40 else 0.15,
         "steady": 1.0,
         "low_adoption": 0.3}[pattern]
    return max(0, int(random.gauss(base * f, seats * 0.05)))


def main():
    random.seed(7)
    (HERE / "data").mkdir(exist_ok=True)
    with open(HERE / "data" / "accounts.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["account_id", "account_name", "seats", "arr_usd", "renewal_date", "owner"])
        for i, (n, seats, r, _) in enumerate(ACCOUNTS, 1):
            w.writerow([f"A{i:03}", n, seats, seats * 6000, TODAY + timedelta(days=r), f"owner{i % 3 + 1}@company.example"])
    n = 0
    with open(HERE / "data" / "events.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["event_id", "account_id", "user_id", "event_date", "feature"])
        for i, (_, seats, _, pattern) in enumerate(ACCOUNTS, 1):
            nfeat = 2 if pattern == "low_adoption" else len(FEATURES)
            for d in range(60):
                day = TODAY - timedelta(days=59 - d)
                if day.weekday() >= 5:
                    continue
                for u in random.sample(range(seats), min(seats, daily_users(pattern, seats, d))):
                    for _ in range(random.randint(1, 4)):
                        n += 1
                        w.writerow([n, f"A{i:03}", f"A{i:03}-U{u:03}", day, random.choice(FEATURES[:nfeat])])
    print(f"wrote {len(ACCOUNTS)} accounts, {n:,} events")


if __name__ == "__main__":
    main()
