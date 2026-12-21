select case when band='00-04' then 'Night' else 'Day' end period,avg((delivered_minutes<=promised_minutes)::int) on_time from read_parquet('data/clean/fact.parquet') where week>0 group by 1;
