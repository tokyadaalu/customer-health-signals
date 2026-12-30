-- staging: typed, de-duplicated events
create table stg_events as
select distinct event_id, account_id, user_id, date(event_date) as event_date, feature
from raw_events;
