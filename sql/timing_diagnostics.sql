select o.source_system,
count(*) as raw_rows,
count(*) filter(where hour(cast(replace(o.created_at,'Z','') as timestamp))<4) as naive_night_rows,
count(*) filter(where hour(n.placed_ist)<4) as corrected_night_rows
from orders o join normalized n using(order_id)
where n.status='DELIVERED' and not n.is_test group by 1;
