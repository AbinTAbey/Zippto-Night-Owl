select experiment_group,band,promo_code,count(*) orders,sum(discount) discount from read_parquet('data/clean/fact.parquet') where promo_code in ('SAVE15','NIGHT15') group by all order by 1,2,3;
