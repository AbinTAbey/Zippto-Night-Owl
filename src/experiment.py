import numpy as np
import pandas as pd
from scipy import stats

def analyze(db,script,save):
    users=db.sql(script('users')).df()
    users['post_orders']=users.day_orders+users.night_orders
    users['conversion']=(users.night_orders>0).astype(int)
    users['day_change']=users.day_orders-users.pre_orders
    balance=[]
    for city,frame in [('All cities',users),*users.groupby('city')]:
        counts=frame.experiment_group.value_counts()
        test=stats.chisquare(counts)
        balance.append([city,counts.control,counts.free_delivery,test.statistic,test.pvalue])
    save('assignment',pd.DataFrame(balance,columns=['city','control','free_delivery','chi_square','p']))
    results=[]
    def compare(frame,label,field,method='Welch',den=None):
        means=[]; variances=[]; ns=[]
        for arm in ['control','free_delivery']:
            g=frame[frame.experiment_group==arm]
            x=g[field].astype(float)
            ns.append(len(x))
            if den:
                y=g[den].astype(float)
                m=x.sum()/y.sum()
                influence=(x-m*y)/y.mean()
            else:
                m=x.mean()
                influence=x
            means.append(m); variances.append(influence.var()/len(x))
        effect=means[1]-means[0]
        se=np.sqrt(sum(variances))
        if method=='Welch':
            df=sum(variances)**2/sum(v*v/(n-1) for v,n in zip(variances,ns))
            crit=stats.t.ppf(.975,df); p=2*stats.t.sf(abs(effect/se),df)
        else:
            crit=stats.norm.ppf(.975)
            pooled=sum(m*n for m,n in zip(means,ns))/sum(ns)
            test_se=np.sqrt(pooled*(1-pooled)*sum(1/n for n in ns)) if method=='Proportions' else se
            p=2*stats.norm.sf(abs(effect/test_se))
        results.append([label,*means,effect,effect-crit*se,effect+crit*se,p,method])
    compare(users,'Night conversion','conversion','Proportions')
    for field in ['night_orders','day_orders','post_orders','night_margin','post_margin','post_variable_margin','night_variable_margin','pre_orders','pre_gmv','day_change']:
        compare(users,field,field)
    compare(users,'Pre AOV','pre_gmv','Clustered ratio','pre_orders')
    compare(users,'Night AOV','night_gmv','Clustered ratio','night_orders')
    compare(users,'All-hours AOV','post_gmv','Clustered ratio','post_orders')
    weeks=db.sql(script('weekly')).df()
    weekly_results=[]
    columns=['metric','control','free_delivery','effect','low','high','p','method']
    for week,g in weeks.groupby('week'):
        compare(g,'Week '+str(week),'converted','Proportions')
        weekly_results.append([week,'conversion',*results[-1][1:]])
        for metric in ['night_orders','night_before_fixed','all_before_fixed','night_margin','all_hours_margin']:
            compare(g,metric,metric)
            weekly_results.append([week,*results.pop()])
    lifts=pd.DataFrame(weekly_results,columns=['week',*columns])
    save('weekly_lifts',lifts)
    conversion=lifts[lifts.metric=='conversion']
    trend=stats.linregress(conversion.week,conversion.effect)
    halfwidth=stats.t.ppf(.975,len(conversion)-2)*trend.stderr
    save('weekly_trend',pd.DataFrame([dict(slope=trend.slope,low=trend.slope-halfwidth,
        high=trend.slope+halfwidth,p=trend.pvalue,df=len(conversion)-2)]))
    # Symmetric two-factor decomposition of orders/user = participation * intensity.
    means=users.groupby('experiment_group')[['conversion','night_orders']].mean()
    means['intensity']=means.night_orders/means.conversion
    diff=means.loc['free_delivery']-means.loc['control']
    extensive=diff.conversion*means.intensity.mean()
    intensive=diff.intensity*means.conversion.mean()
    assert np.isclose(extensive+intensive,diff.night_orders)
    save('frequency_decomposition',means.assign(participation_component=extensive,
        intensity_component=intensive,total_lift=diff.night_orders).reset_index())
    weeks['slope_component']=(weeks.week-4.5)*weeks.converted/42
    slopes=weeks.groupby(['customer_id','experiment_group'],as_index=False).slope_component.sum()
    compare(slopes,'Weekly conversion slope','slope_component')
    save('experiment',pd.DataFrame(results,columns=['metric','control','free_delivery','effect','low','high','p','method']))

