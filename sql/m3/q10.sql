select sum(rows_affected) removed from read_csv_auto('report/cleaning_log.csv') where issue in ('Identical extra copies','Additional copies after city/time normalization');
