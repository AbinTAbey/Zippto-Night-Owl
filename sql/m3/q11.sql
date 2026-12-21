select rows_affected utc_rows from read_csv_auto('report/cleaning_log.csv') where issue='UTC events';
