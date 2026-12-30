-- usage in the last 14 days vs the 14 days before, per account
create table account_usage as
select a.account_id,
       count(case when e.event_date >  date(:as_of, '-14 day') then 1 end)                          as events_last_14d,
       count(case when e.event_date <= date(:as_of, '-14 day')
                   and e.event_date >  date(:as_of, '-28 day') then 1 end)                           as events_prev_14d,
       -- average daily active users on working days (more sensitive than distinct users over 14 days)
       round(1.0 * count(distinct case when e.event_date > date(:as_of, '-14 day') then e.user_id || e.event_date end)
             / max(count(distinct case when e.event_date > date(:as_of, '-14 day') then e.event_date end), 1), 1) as avg_dau_14d,
       count(distinct case when e.event_date > date(:as_of, '-14 day') then e.feature end)          as features_used_14d
from raw_accounts a
left join stg_events e on e.account_id = a.account_id
group by a.account_id;
