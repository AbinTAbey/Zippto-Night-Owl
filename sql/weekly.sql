select a.customer_id,a.experiment_group,w.week,
cast(count(f.order_id)>0 as integer) converted from experiment_assignment a cross join range(1,9) w(week)
left join fact f on a.customer_id=f.customer_id and w.week=f.week and f.band='00-04' group by all;
