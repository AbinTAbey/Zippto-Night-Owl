with f as (select city,count(*) orders,sum(variable_margin) variable,sum(margin) allocated_margin
from fact where week>0 and band='00-04' group by city),
n as (select city,count(*) store_nights,sum(fixed_cost) fixed,sum(case when orders=0 then fixed_cost else 0 end) idle_fixed from store_nights group by city)
select coalesce(f.city,'All cities') city,sum(orders) orders,sum(store_nights) store_nights,sum(idle_fixed) idle_fixed,
sum(variable)/sum(orders) pre_fixed_per_order,(sum(variable)-sum(fixed))/sum(orders) cm_per_order,
sum(variable)-sum(fixed) total_margin,sum(orders)/sum(store_nights) orders_per_night,
case when sum(variable)>0 then (sum(fixed)/sum(store_nights))/(sum(variable)/sum(orders)) end break_even,
(sum(variable)-0.75*sum(fixed))/sum(orders) lower_cost_cm,(sum(variable)-1.25*sum(fixed))/sum(orders) higher_cost_cm
from f join n using(city) group by grouping sets ((f.city),()) order by city;
