select a.customer_id,a.experiment_group,w.week,
cast(count(*) filter(where f.band='00-04')>0 as integer) converted,
count(*) filter(where f.band='00-04') night_orders,
coalesce(sum(f.margin) filter(where f.band='00-04'),0) night_margin,
coalesce(sum(f.variable_margin) filter(where f.band='00-04'),0) night_before_fixed,
coalesce(sum(f.variable_margin),0) all_before_fixed,
coalesce(sum(f.margin),0) all_hours_margin
from experiment_assignment a cross join range(1,9) w(week)
left join fact f on a.customer_id=f.customer_id and w.week=f.week group by all;
