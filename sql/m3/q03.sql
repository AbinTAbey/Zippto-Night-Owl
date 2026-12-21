select avg((band='00-04')::int) night_share from read_parquet('data/clean/fact.parquet') where week>0;
