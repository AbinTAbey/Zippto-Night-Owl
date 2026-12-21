select count(*) filter(where week<=0 and band='00-04') pre_night,
count(*) filter(where week>0 and band='00-04') post_night,
count(*) filter(where week>0 and band='00-04' and experiment_group='free_delivery') waived_orders,
sum(fee_difference) filter(where week>0 and band='00-04') waived_fees,
count(*) filter(where refund>0) refunded_sales, sum(refund) refunds,
sum(gmv)-sum(refund) net_gmv_before_discount
from fact;
