with filtered as (
 select * from read_parquet(?) where (? is null or city=?) and (? is null or band=?)
 and (? is null or week=?) and (? is null or experiment_group=?)
), visits as (select *,count(*) over(partition by customer_id) as n from filtered)
select count(*) orders,coalesce(sum(gmv),0) gmv,avg(gmv) aov,avg(variable_margin) margin_per_order,
count(distinct customer_id) filter(where n>=2)::double/nullif(count(distinct customer_id),0) repeat_rate,
avg((delivered_minutes<=promised_minutes)::int) on_time from visits;
