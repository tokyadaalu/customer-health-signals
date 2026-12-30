-- health score (0-100) = 40% usage trend + 35% seat adoption + 25% feature breadth
-- seat adoption = avg daily active users / seats; 60% daily adoption counts as fully adopted
create table account_health as
with m as (
    select a.account_id, a.account_name, cast(a.seats as int) as seats, a.arr_usd, a.renewal_date, a.owner,
           u.events_last_14d, u.events_prev_14d, u.avg_dau_14d, u.features_used_14d,
           round(1.0 * u.events_last_14d / max(u.events_prev_14d, 1), 2)           as usage_trend,
           round(u.avg_dau_14d / a.seats, 2)                                        as seat_adoption,
           cast(julianday(a.renewal_date) - julianday(:as_of) as int)              as days_to_renewal
    from raw_accounts a join account_usage u using (account_id)
), s as (
    select *, round(40 * min(usage_trend, 1.25) / 1.25
                  + 35 * min(seat_adoption / 0.6, 1.0)
                  + 25 * min(features_used_14d / 5.0, 1.0)) as health_score
    from m
), c as (
    select *,
           case when health_score < 60 or usage_trend < 0.8       then 'at_risk'
                when usage_trend < 0.9                            then 'watch'
                when seat_adoption >= 0.6 and usage_trend >= 1.1  then 'expand'
                else 'healthy' end as status
    from s
)
select *,
       case when status = 'at_risk' and days_to_renewal <= 90 then 'URGENT: rescue before renewal'
            when status = 'at_risk'                           then 'Plan adoption review'
            when status = 'watch'                             then 'Check in with champion'
            when status = 'expand'                            then 'Open expansion conversation'
            else 'No action' end as next_action
from c;
