with events as (select *, case when hour(placed_ist)<4 then '00-04' when hour(placed_ist)<10 then '04-10' when hour(placed_ist)<16 then '10-16' when hour(placed_ist)<20 then '16-20' else '20-24' end band from read_parquet('data/clean/normalized.parquet') where not is_test),
rates as (select city,band,count(*) filter(where status='CANCELLED') cancelled,count(*) filter(where status in ('DELIVERED','CANCELLED')) attempts from events group by all),
refunds as (select city,band,count(*) delivered,count(*) filter(where refund>0) refunded from read_parquet('data/clean/fact.parquet') group by all)
select * ,refunded::double/nullif(delivered,0) refund_rate,cancelled::double/nullif(attempts,0) cancel_rate from rates full join refunds using(city,band) order by 1,2;
