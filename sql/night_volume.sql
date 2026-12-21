select week+8 as study_week, experiment_group,count(*) orders
from read_parquet('data/clean/fact.parquet')
where week between 1 and 8 and band='00-04'
group by all order by 1,2;
