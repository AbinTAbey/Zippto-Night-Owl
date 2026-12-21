select city,band,week,count(*) orders,round(sum(gmv),2) gmv,round(avg(gmv),2) aov from read_parquet('data/clean/fact.parquet') group by all order by 1,2,3;
