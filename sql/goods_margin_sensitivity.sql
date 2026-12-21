with night as (
    select count(*) as orders, sum(gmv-discount-refund) as net_sales,
           sum(delivery_fee-rider_cost-packaging) as other_contribution
    from fact where week between 1 and 8 and band='00-04'
), shifts as (
    select sum(fixed_cost) as cost from store_nights
), scenarios as (
    select * from (values (1,'No-COGS strawman (not economically meaningful)',1.0),
                          (2,'Lower margin',0.18),
                          (4,'Higher margin',0.26)) v(seq,scenario,rate)
    union all select 3,'Cost sheet',rate from params
)
select scenario,rate,(rate*net_sales+other_contribution)/orders as before_shift,
       (rate*net_sales+other_contribution-cost)/orders as after_shift,
       (cost-other_contribution)/net_sales as break_even_goods_margin
from scenarios cross join night cross join shifts order by seq;
