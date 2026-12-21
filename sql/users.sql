select a.customer_id,a.experiment_group,c.city,
count(f.order_id) filter(where week<=0) pre_orders,
coalesce(sum(gmv) filter(where week<=0),0) pre_gmv,
count(f.order_id) filter(where week>0 and band='00-04') night_orders,
count(f.order_id) filter(where week>0 and band!='00-04') day_orders,
coalesce(sum(gmv) filter(where week>0 and band='00-04'),0) night_gmv,
coalesce(sum(gmv) filter(where week>0),0) post_gmv,
coalesce(sum(margin) filter(where week>0 and band='00-04'),0) night_margin,
coalesce(sum(variable_margin) filter(where week>0),0) post_variable_margin,
coalesce(sum(variable_margin) filter(where week>0 and band='00-04'),0) night_variable_margin,
coalesce(sum(margin) filter(where week>0),0) post_margin
from experiment_assignment a join customers c using(customer_id) left join fact f using(customer_id) group by all;

