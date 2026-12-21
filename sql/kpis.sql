with orders as (
 select *, count(*) filter(where week>0 and band='00-04') over () as network_night_orders
 from read_parquet(?)
), shifts as (
 select sum(fixed_cost) as total_cost from read_parquet(?)
), filtered as (
 select * from orders cross join shifts
 where (? is null or city=?)
 and (? is null or list_contains([band,case when band<>'00-04' then 'Day' end],?))
 and (? is null or list_contains([week::varchar,case when week>0 then 'Post-launch' end],?::varchar))
 and (? is null or experiment_group=?)
), visits as (select *,count(*) over(partition by customer_id) as n from filtered)
select count(*) orders,coalesce(sum(gmv),0) gmv,avg(gmv) aov,avg(variable_margin) margin_per_order,
count(distinct customer_id) filter(where n>=2)::double/nullif(count(distinct customer_id),0) repeat_rate,
avg((delivered_minutes<=promised_minutes)::int) on_time,
avg(0.22*(gmv-discount)+delivery_fee-rider_cost-packaging -
    case when week>0 and band='00-04' then total_cost/nullif(network_night_orders,0) else 0 end
) brief_margin_per_order
from visits;
