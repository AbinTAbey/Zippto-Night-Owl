select city,band,count(*) orders,sum(gmv) gmv,sum(discount) discount,sum(refund) refunds,
sum(gmv-discount-refund) net_goods_sales,sum(goods_revenue) goods_revenue,sum(reference_fee) reference_fees,
sum(fee_difference) fee_reduction,sum(delivery_fee) collected_fees,sum(net_revenue) revenue,
sum(rider_cost) rider,sum(packaging) packaging,sum(variable_margin) before_fixed,
sum(allocated_fixed) allocated,sum(margin) contribution,avg(margin) cm_per_order
from fact where week>0 group by all order by band,city;
