# Customer Health & Renewal-Risk Signals

**Problem:** account teams find out a customer stopped using the product when the renewal is already lost.
**Solution:** product usage events are modelled in SQL into a daily health score; at-risk accounts close to renewal
raise an urgent alert to the owner, and growing accounts are flagged for expansion. Scores are pushed to the CRM.

```
usage events -> stg_events -> account_usage (14d vs prior 14d, daily active users, features)
             -> account_health (score + status + next action) -> data tests -> CRM + Slack
```

**Health score (0-100)** = 40% usage trend + 35% seat adoption (avg daily active users / seats) + 25% feature breadth.

| Status | Rule | Action |
|---|---|---|
| at_risk | score < 60 or usage down > 20% | URGENT if renewal <= 90 days |
| watch | usage down 10-20% | check in with champion |
| expand | >= 60% daily seat adoption and usage up >= 10% | open expansion conversation |

## Run
```bash
python generate_events.py   # 8 accounts, ~13k synthetic events
python run_models.py        # builds models in file order (dbt-style), runs data tests, dry-run CRM/Slack
```
Set `HUBSPOT_TOKEN` and `SLACK_WEBHOOK_URL` to go live. Models are plain SQL in `models/` and port directly to dbt.
