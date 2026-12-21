-- Apply the control order mix and city-specific control demand to the full eligible population.
with assignment as (
    select city,count(*) as assigned,count(*) filter(where experiment_group='control') as controls
    from experiment_assignment join customers using(customer_id) group by city
), capacity as (
    select city,count(*) as shifts,sum(fixed_cost) as fixed from store_nights group by city
), paid as (
    select city,count(*) as paid_orders, avg(variable_margin) as before_shift,
           avg(margin) as after_observed_allocation
    from fact where week between 1 and 8 and band='00-04' and experiment_group='control'
    group by city
)
select city, paid_orders, before_shift, after_observed_allocation,
       paid_orders*assigned::double/controls as projected_orders,
       projected_orders/shifts as projected_orders_per_shift,
       before_shift-fixed/projected_orders as after_projected_shift,
       fixed/shifts/before_shift as break_even_orders
from paid join capacity using(city) join assignment using(city) order by city;
