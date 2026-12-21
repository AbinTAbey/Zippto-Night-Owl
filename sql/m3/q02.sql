select city,round(sum(gmv-refund),2) net_gmv from read_parquet('data/clean/fact.parquet') where week>0 group by 1 order by 2 desc;
