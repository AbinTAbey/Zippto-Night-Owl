select case when band='00-04' then 'Night' else 'Day' end period,avg(gmv) aov from read_parquet('data/clean/fact.parquet') where week>0 group by 1;
