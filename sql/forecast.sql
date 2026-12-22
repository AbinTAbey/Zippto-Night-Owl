-- Run from the repository root. Include every date and assignment stratum.
with dates as (
    select date::date as service_date, 9+floor(day_offset/7)::int as week
    from generate_series(date '2026-09-28',date '2026-11-22',interval '1 day') t(date)
    cross join lateral (select date_diff('day',date '2026-09-28',date) day_offset)
), assignment as (
    select city,experiment_group,count(*) assigned
    from read_parquet('data/clean/experiment_assignment.parquet')
    join read_parquet('data/clean/customers.parquet') using(customer_id)
    group by all
), orders as (
    select f.city,f.experiment_group,service_date,count(*) orders,
           sum(variable_margin-delivery_fee) contribution_excluding_fee,
           count(*) filter(where f.city<>c.city) city_mismatches
    from read_parquet('data/clean/fact.parquet') f
    join read_parquet('data/clean/customers.parquet') c using(customer_id)
    where week between 1 and 8 and band='00-04'
    group by all
), shifts as (
    select city,sum(fixed_cost)/count(distinct service_date) cost_per_night
    from read_parquet('data/clean/store_nights.parquet') group by city
)
select service_date,week,city,experiment_group,assigned,coalesce(orders,0) orders,
       coalesce(contribution_excluding_fee,0) contribution_excluding_fee,
       coalesce(city_mismatches,0) city_mismatches,cost_per_night
from dates cross join assignment left join orders using(service_date,city,experiment_group)
join shifts using(city) order by all;
