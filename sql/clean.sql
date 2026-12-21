create table city_map as
select * from (values ('Bengaluru','Bengaluru'),('bengaluru ','Bengaluru'),('Bangalore','Bengaluru'),('BLR','Bengaluru'),('Mumbai','Mumbai'),('mumbai','Mumbai'),('Bombay','Mumbai'),('Gurugram','Gurugram'),('Gurgaon','Gurugram'),('gurugram','Gurugram'),('Hyderabad','Hyderabad'),('hyderabad ','Hyderabad'),('Hyd','Hyderabad')) m(raw_city,city);
create table normalized as
select distinct o.* exclude(city,created_at,source_system), m.city,
case when right(created_at,1)='Z' then cast(replace(created_at,'Z','') as timestamp)+interval '5 hours 30 minutes'
when source_system='app' then cast(created_at as timestamp) end as placed_ist
from orders o left join city_map m on o.city=m.raw_city;
create table eligible as select * from normalized where not is_test and status='DELIVERED';
create table base as select o.*, o.placed_ist::date as service_date, hour(o.placed_ist) as hour,
cast(floor(date_diff('day',p.launch,o.placed_ist::date)/7.0)+1 as integer) as week,
case when hour<4 then '00-04' when hour<10 then '04-10' when hour<16 then '10-16' when hour<20 then '16-20' else '20-24' end as band,
a.experiment_group, coalesce(-r.gmv,0) as refund, h.rider_cost_per_order as rider_cost,
p.packaging as packaging, p.rate*(o.gmv-o.discount-refund) as goods_revenue,
case when band='00-04' and week>0 then 25.0 else 15.0 end as reference_fee,
reference_fee-o.delivery_fee as fee_difference, goods_revenue+o.delivery_fee as net_revenue,
net_revenue-rider_cost-packaging as variable_margin
from eligible o cross join params p
left join normalized r on r.order_id=o.order_id||'-R' and r.status='REFUNDED' and not r.is_test
join experiment_assignment a on a.customer_id=o.customer_id
join cost_rider_by_hour h on h.hour=hour(o.placed_ist);
create table store_nights as
select s.store_id,s.city,d.dt::date service_date,count(b.order_id) orders,p.fixed as fixed_cost,
coalesce(sum(b.variable_margin),0) as variable_margin
from stores s cross join params p cross join lateral generate_series(p.launch,p.launch+interval '55 days',interval '1 day') d(dt)
left join base b on b.store_id=s.store_id and b.service_date=d.dt::date and b.band='00-04'
where s.night_enabled group by all;
create table fact as select b.*,coalesce(n.fixed_cost/nullif(n.orders,0),0) as allocated_fixed,
variable_margin-allocated_fixed as margin from base b
left join (select store_id,service_date,fixed_cost,orders from store_nights) n
on n.store_id=b.store_id and n.service_date=b.service_date and b.band='00-04';
