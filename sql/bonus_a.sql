with users as (
    select a.customer_id, a.experiment_group,
           count(*) filter(where week>0 and band='00-04')>0 night_active,
           count(*) filter(where week<=0 and band!='00-04') pre_day,
           count(*) filter(where week>0 and band!='00-04') post_day
    from read_parquet('data/clean/experiment_assignment.parquet') a
    left join read_parquet('data/clean/fact.parquet') f using(customer_id)
    group by 1,2
)
select case when grouping(night_active)=0 then 'Descriptive' else 'Randomized' end comparison,
       coalesce(experiment_group,case when night_active then 'Night active' else 'Other users' end) cohort,
       count(*) users, avg(pre_day) pre_day_per_user, avg(post_day) post_day_per_user,
       avg(post_day-pre_day) change_per_user
from users group by grouping sets ((night_active),(experiment_group)) order by 1,2;
