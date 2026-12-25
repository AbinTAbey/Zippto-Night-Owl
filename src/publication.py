from pathlib import Path
from textwrap import fill
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import pandas as pd
from pypdf import PdfReader, PdfWriter
from io import BytesIO

OUT=Path('report')
INK='#142d3a'
TEAL='#00796f'
RUST='#a64832'
def load(name):
    return pd.read_csv(OUT/(name+'.csv'))
def page(section,title,foot):
    fig=plt.figure(figsize=(8.27,11.69),facecolor='#ffffff')
    fig.text(.09,.943,'ZIP P T O   /   FINANCE & ANALYTICS'.replace('ZIP P T O','ZIPPTO'),fontsize=10,color=TEAL,weight='bold')
    fig.text(.09,.90,section.upper(),fontsize=10,color='#526872')
    fig.text(.09,.85,title,fontsize=23,color=INK,weight='bold')
    fig.text(.09,.046,foot,fontsize=8,color='#526872')
    return fig
def para(fig,y,heading,body,width=87):
    fig.text(.09,y,heading,fontsize=13,color=TEAL,weight='bold',va='top')
    fig.text(.09,y-.032,fill(body,width),fontsize=10.4,color=INK,linespacing=1.45,va='top')
def finish(pdf,fig):
    pdf.savefig(fig)
    plt.close(fig)
def grid(fig,rect,columns,rows,widths,font=9,height=1.65):
    ax=fig.add_axes(rect)
    ax.axis('off')
    t=ax.table(cellText=rows,colLabels=columns,colWidths=widths,loc='center',cellLoc='center')
    t.auto_set_font_size(False)
    t.set_fontsize(font)
    t.scale(1,height)
    for (i,j),cell in t.get_celld().items():
        cell.set_edgecolor('#ced9d9')
        if i==0:
            cell.set_facecolor(INK)
            cell.set_text_props(color='white',weight='bold')
        elif i%2==0:
            cell.set_facecolor('#f1f6f5')

def weekly_page(pdf):
    fig=page('06  /  Weekly experiment','The fee waiver, week by week','Sources: sql/weekly.sql and report/weekly_lifts.csv   |   6')
    df=load('weekly_lifts').set_index(['week','metric'])
    metrics=[('conversion','Conversion (pp)',100,2),('night_orders','Night orders',1,3),
             ('night_before_fixed','Night INR',1,2),('all_before_fixed','All INR',1,2),('night_margin','Night INR*',1,2),('all_hours_margin','All INR*',1,2)]
    rows=[]
    for week in range(1,9):
        row=[week]
        for key,label,scale,precision in metrics:
            r=df.loc[(week,key)]
            nums=[format(r[k]*scale,f'+.{precision}f') for k in ['effect','low','high']]
            row.append(nums[0]+'\n['+nums[1]+', '+nums[2]+']')
        rows.append(row)
    fig.text(.09,.79,'Treatment minus control per assigned user, with pointwise 95% intervals.',fontsize=11)
    grid(fig,[.065,.49,.87,.28],['Week']+[m[1] for m in metrics],rows,[.06,.16,.15,.15,.16,.16,.16],7,2.0)
    for i,(key,label,scale,precision) in enumerate(metrics[:4]):
        v=df.xs(key,level='metric')
        ax=fig.add_axes([.13+.46*(i%2),.281-.175*(i//2),.32,.09])
        ax.errorbar(v.index,v.effect*scale,yerr=[(v.effect-v.low)*scale,(v.high-v.effect)*scale],fmt='o-',color=TEAL,ms=3,capsize=2)
        ax.axhline(0,color=INK,lw=.65)
        ax.set_title(label,fontsize=9)
        ax.set_xticks(range(1,9))
        ax.tick_params(labelsize=8)
        ax.spines[['top','right']].set_visible(False)
    fig.text(.09,.405,'Night and all-hours INR hold shifts fixed. *Accounting view includes allocated shifts.',fontsize=9)
    fig.text(.43,.065,'Week since launch',fontsize=9)
    finish(pdf,fig)

def proxy_page(pdf):
    fig=page('07  /  Paid delivery','Which cities cover paid shifts?','Sources: sql/control_proxy.sql and report/frequency_decomposition.csv   |   7')
    proxy=load('control_proxy')
    rows=[[r.city,*[f'{x:.2f}' for x in [r.before_shift,r.after_observed_allocation,r.after_projected_shift,r.projected_orders_per_shift,r.break_even_orders]]] for r in proxy.itertuples()]
    fig.text(.09,.79,'Night contribution per control order (INR) and orders per scheduled store-night',fontsize=10)
    grid(fig,[.07,.58,.86,.18],['City','Before\nshift','After shift\nobserved','After shift\nprojected','Projected\norders','Break-even\norders'],rows,[.19,.15,.16,.17,.16,.17],9,2.1)
    para(fig,.55,'Why the two after-shift figures differ','Observed margin assigns each control order its share of a shift shared with treatment orders. The no-waiver proxy scales city control orders by assigned users divided by control users, then charges the full shift schedule. It assumes control demand and basket mix carry over. Bengaluru alone covers shifts at projected volume.')
    d=load('frequency_decomposition').set_index('experiment_group')
    c=d.loc['control']; t=d.loc['free_delivery']
    para(fig,.34,'What accounts for the additional night orders?',f'Over eight weeks, participation moved from {c.conversion:.2%} to {t.conversion:.2%}. Orders per night-active user moved from {c.intensity:.3f} to {t.intensity:.3f}. Of the extra {t.total_lift:.4f} orders per assigned user, {t.participation_component:.4f} comes from participation and {t.intensity_component:.4f} from orders per active user.')
    para(fig,.17,'How to read the split','Orders per assigned user equal participation times orders per active user. Multiply each arm difference by the other factor’s two-arm average to split the interaction equally. Active users are selected after assignment, so this arithmetic cannot identify individual habit changes.')
    finish(pdf,fig)

def forecast_page(pdf):
    fig=page('11  /  Demand forecast','Four weeks of night demand','Sources: sql/forecast.sql and src/forecast.py   |   11')
    forecast=load('forecast')
    scenarios=forecast[(forecast.geography=='Network')&(forecast.period=='Four weeks')]
    ax=fig.add_axes([.08,.49,.84,.31])
    ax.imshow(plt.imread(OUT/'forecast.png'))
    ax.axis('off')
    rows=[[r.scenario,f'{r.orders:,.0f}',f'{r.orders_p10:,.0f} to {r.orders_p90:,.0f}',
           f'{r.margin_before_shifts:,.0f}',f'{r.margin_after_shifts:,.0f}'] for r in scenarios.itertuples()]
    grid(fig,[.07,.374,.86,.1],['Scenario','Orders','80% order PI','Before shifts','After shifts'],rows,[.24,.16,.22,.19,.19],9,1.7)
    meta=load('forecast_metadata').iloc[0]
    scores=load('forecast_backtest').query("geography=='Network'").pivot(index='model',columns='method',values='wape')
    score_text=', '.join(f'{m} {scores.loc[m,"Fixed origin"]:.2%} / {scores.loc[m,"Rolling origin"]:.2%}' for m in ['Naive','Last-four mean','Linear trend','Damped trend'])
    selection=('No model beat naive on either check.' if (scores.drop('Naive')>=scores.loc['Naive']).all().all()
               else 'Selection requires beating naive on both checks.')
    para(fig,.34,'Backtest WAPE, fixed origin / rolling origin',
         f'{score_text}. Selected {meta.selected.lower()}. {selection}')
    fixed=scenarios.shift_cost.iloc[0]
    para(fig,.23,'Contribution in INR, with refund reversals',
         f'Scale the arm rate to each city population. Status quo uses observed arm sizes. Fees are INR 0 and 25 for free and paid orders. All scenarios deduct INR {fixed:,.0f} in scheduled shifts.')
    para(fig,.145,'Forecast limits',
         f'{int(meta.history_weeks)} observed weeks. No clear weekday pattern (p={meta.weekday_p:.2f}). Arms nearly met by week 16. Nobody had a waiver withdrawn. Intervals exclude uncertainty about withdrawing the waiver.')
    finish(pdf,fig)


def forecast_sensitivity_page(pdf):
    fig=page('12  /  Forecast sensitivity','What if recent demand is the baseline?',
             'Sources: report/forecast_sensitivity.csv and src/forecast.py   |   12')
    data=load('forecast_sensitivity')
    waived=data[data.scenario=='Waiver continues'].set_index('geography')
    paid=data[data.scenario=='Waiver ends'].set_index('geography')
    gain=paid.margin_after_shifts-waived.margin_after_shifts
    rows=[]
    for geo in waived.index:
        rows.append([geo,f'{waived.loc[geo,"orders"]:,.0f}',f'{paid.loc[geo,"orders"]:,.0f}',
                     f'{waived.loc[geo,"margin_after_shifts"]:,.0f}',f'{paid.loc[geo,"margin_after_shifts"]:,.0f}'])
    fig.text(.09,.795,'Weeks 17-20 using average weekly arm rates from study weeks 13-16.',fontsize=10,color=INK)
    fig.text(.09,.758,'Refund-adjusted contribution after shifts, in INR.',fontsize=10,color=INK)
    grid(fig,[.065,.46,.87,.26],['Market','Waived\norders','Paid\norders','Waived\nmargin','Paid\nmargin'],
         rows,[.24,.17,.17,.21,.21],9,2.05)
    better='every city and the network' if (gain>0).all() else 'the network'
    para(fig,.39,'Ending the waiver still improves projected contribution',
         f'The paid scenario is ahead in {better}. The network improves by INR {gain.loc["Network"]:,.0f} over four weeks, with the same shift schedule.')
    para(fig,.25,'Assumptions',
         'The paid scenario applies control demand to everyone. The waiver scenario applies the free-delivery rate to everyone. Both use the same per-order refund treatment as the main forecast.')
    finish(pdf,fig)


def ai_judgment_page(pdf):
    title, *paragraphs = Path('docs/ai_judgment.md').read_text(encoding='utf8').strip().split('\n\n')
    fig = page('13  /  M7', title.removeprefix('# '), 'Source: docs/ai_judgment.md   |   13')
    for y, paragraph in zip([.79, .635, .42, .175], paragraphs, strict=True):
        heading, body = paragraph.split(': ', 1)
        para(fig, y, heading + ':', body, width=80)
    finish(pdf, fig)


def publish():
    n=load('night').set_index('city')
    total=n.loc['All cities']
    e=load('experiment').set_index('metric')
    conv=e.loc['Night conversion']; var=e.loc['post_variable_margin']
    freq=e.loc['night_orders']; day=e.loc['day_orders']; slope=e.loc['Weekly conversion slope']
    scenarios=load('goods_margin_sensitivity')
    threshold=scenarios.break_even_goods_margin.iloc[0]
    sensitivity=[[r.scenario,f'{r.rate:.0%}',f'{r.before_shift:+.2f}',f'{r.after_shift:+.2f}'] for r in scenarios.itertuples()]
    titles=['Scenario','Goods margin','Before shifts','After shifts']
    citation='The notes field of data/raw/cost_sheet.json specifies 22% x (GMV - discount) + delivery fee and charges every enabled store-night since launch. Applying the rate to linked refunds is an accounting assumption.'
    conclusion='Night orders cover variable costs in all four scenarios. At goods margins of 18%, 22% and 26%, the network loses money after store shifts. The sign reverses when the literal brief credits every rupee of net merchandise sales and omits the cost of goods sold.'
    conclusion+=f' The network breaks even at a goods margin of {threshold:.2%}, holding volume, fees and costs fixed.'
    heading='## Goods margin sensitivity'
    doc=Path('docs/margin_definition.md')
    body=doc.read_text(encoding='utf8').split(heading)[0].rstrip()
    lines=['','',heading,'',citation,'','Network average in INR per post-launch night delivery. Fees, discounts, refunds, fulfillment costs and the shift schedule are identical across rows.','','| '+' | '.join(titles)+' |','|---|---:|---:|---:|']
    lines+=['| '+' | '.join(record)+' |' for record in sensitivity]
    lines+=['',conclusion,'','The schedule covers 16 enabled stores x 56 nights = 896 store-nights.','',
            'Source: `sql/goods_margin_sensitivity.sql` and `report/night.csv`.','']
    doc.write_text(body+'\n'.join(lines),encoding='utf8')
    frequency=f'Free delivery added {freq.effect:.4f} night orders per assigned user (95% CI {freq.low:.4f} to {freq.high:.4f}, p={freq.p:.2e}).'
    trend=f'Weekly conversion lift declined by {abs(slope.effect)*100:.3f} percentage points per week (signed slope {slope.effect*100:.3f}, 95% CI {100*slope.low:.3f} to {100*slope.high:.3f}, p={slope.p:.2e}).'
    check=load('weekly_trend').iloc[0]
    def effect(row,scale=1):
        return f'{row.effect*scale:+.2f} (95% CI {row.low*scale:+.2f} to {row.high*scale:+.2f})'
    with PdfPages(OUT/'cfo_memo.pdf') as pdf:
        fig=page('Decision memo   /   CFO','End the blanket night fee waiver','Sources: sql/night.sql, sql/users.sql, sql/weekly.sql & src/experiment.py   |   INR   |   1 / 1')
        para(fig,.802,'Hold expansion. Reassess each store at renewal.',
             'Keep serving orders where the night shift is already paid for. Before renewing a shift, require credible demand to cover its fixed cost. Review Gurugram and Hyderabad first: about 21 paid orders per shift against 38-40 needed.')
        para(fig,.662,'1   Orders pay for fulfillment. The shifts lose money.',
             f'Across {total.orders:,.0f} night deliveries, refund-adjusted contribution was INR {total.pre_fixed_per_order:.2f} before store costs and INR {total.cm_per_order:.2f} after them. Q6 excludes refund reversals and gives INR {load("m3_margin").set_index("period").loc["Night","margin"]:.2f}.')
        para(fig,.523,'2   Holding shifts fixed, the waiver cost INR 7.75 per user.',
             f'{frequency} Over eight weeks, the all-hours contribution effect was INR {effect(var)} per assigned user with shifts held fixed.')
        para(fig,.383,'3   The weekly conversion advantage narrowed.',
             f'{trend} In weeks 7 and 8, the lift estimates were {100*e.loc["Week 7","effect"]:+.2f} and {100*e.loc["Week 8","effect"]:+.2f} points. Both intervals include zero.')
        para(fig,.237,'What would change the decision',
             'Reopen expansion if paid deliveries repeatedly cover each proposed shift and service quality holds. Reconsider the waiver if a longer randomized follow-up shows positive all-hours contribution. Shift avoidability, inventory availability and retention beyond the trial remain unknown.')
        finish(pdf,fig)
    assert len(PdfReader(OUT/'cfo_memo.pdf').pages)==1
    findings=BytesIO()
    with PdfPages(findings) as pdf:
        fig=page('01  /  Cleaning','From ledger rows to deliveries','Sources: report/reconciliation.csv, cleaning_log.csv and time_check.csv    |    1')
        rec=load('reconciliation')
        ax=fig.add_axes([.09,.58,.82,.22]); ax.axis('off')
        tab=ax.table(cellText=[[r.stage,f'{r.rows:,.0f}',f'{r.gross_delivered_gmv:,.0f}'] for r in rec.itertuples()],colLabels=['Stage','Ledger rows','Delivered GMV (INR)'],loc='center',cellLoc='left',colLoc='left',colWidths=[.38,.24,.38]);tab.auto_set_font_size(False);tab.set_fontsize(9);tab.scale(1,1.7)
        para(fig,.55,'One order, one local instant','Convert explicit UTC timestamps to IST and read offset-free app times as local. Collapse identical normalized events, then verify ID uniqueness. All 900 customer-key orphans are test events. Remove flagged tests and cancellations. Attach 10,005 signed refunds to their original deliveries.')
        t=load('time_check')
        ax=fig.add_axes([.12,.222,.76,.17]); ax.bar(t.week,t.night_orders,color=TEAL); ax.set(xlabel='Week relative to launch (first post week = 1)',ylabel='Night deliveries'); ax.spines[['top','right']].set_visible(False)
        para(fig,.14,'Window check',f'Night deliveries rise from zero before launch to {total.orders:,.0f} after launch. Agreement across duplicate UTC/app pairs independently checks the timezone interpretation.')
        finish(pdf,fig)
        fig=page('02  /  Unit economics','No city covered its night shifts','Sources: sql/economics.sql and sql/night.sql    |    2')
        cities=n.drop('All cities')
        bands=load('economics')
        matrix=bands.set_index(['band','city'])
        rows=[]
        for band in sorted(bands.band.unique()):
            cells=[band]
            for city in cities.index:
                r=matrix.loc[(band,city)]
                cells.append(f'{r.before_fixed/r.orders:.2f} / {r.cm_per_order:.2f}')
            rows.append(cells)
        fig.text(.09,.785,'INR per delivered order: before shifts / after shifts (accounting view)',fontsize=11)
        grid(fig,[.07,.53,.86,.20],['IST band',*cities.index],rows,[.16,.21,.21,.21,.21],9,1.85)
        para(fig,.45,'The operating gap',f'Night contribution totaled INR {total.total_margin:,.0f}. Bengaluru came closest at INR {cities.loc["Bengaluru","cm_per_order"]:.2f} per order. At 25% lower fixed costs the network would still lose INR {abs(total.lower_cost_cm):.2f} per order. At 25% higher costs the loss would reach INR {abs(total.higher_cost_cm):.2f}.')
        b=load('economics').query("band=='00-04'").sum(numeric_only=True)
        para(fig,.292,'Where the money goes',f'Gross GMV of INR {b.gmv:,.0f}, less discounts of {b.discount:,.0f} and refunds of {b.refunds:,.0f}, yields net goods sales. Retain 22% and add INR {b.collected_fees:,.0f} in fees after waivers of {b.fee_reduction:,.0f}. Deduct INR {b.rider:,.0f} for riders, {b.packaging:,.0f} for packaging and {b.allocated:,.0f} for store shifts.')
        para(fig,.133,'Accounting boundary','Refunds reverse goods sales at the goods margin rate. The cost sheet excludes corporate overhead. Complete city and hour-band bridges are in economics.csv.')
        finish(pdf,fig)
        fig=page('03  /  Randomized trial','Waiver cost INR 7.75 per user','Sources: sql/users.sql, sql/weekly.sql, src/experiment.py and report/assignment.csv    |    3')
        para(fig,.80,'Primary endpoint: any night delivery',f'Control conversion was {conv.control:.2%} and free delivery conversion was {conv.free_delivery:.2%}. The difference of {effect(conv,100)} percentage points includes zero (p={conv.p:.3f}). All assigned users enter each arm denominator.')
        para(fig,.655,'Frequency, basket size and substitution',f'{frequency} Night gross AOV changed by INR {effect(e.loc["Night AOV"])}. Day orders per user changed by {effect(day)}.')
        weekly=e.loc[[f'Week {w}' for w in range(1,9)]]
        ax=fig.add_axes([.16,.354,.70,.15])
        ax.errorbar(range(1,9),weekly.effect*100,yerr=[(weekly.effect-weekly.low)*100,(weekly.high-weekly.effect)*100],fmt='o-',color=TEAL,capsize=3)
        ax.axhline(0,color=INK,lw=.7);ax.set(xlabel='Week since launch',ylabel='Lift (pp), 95% CI');ax.spines[['top','right']].set_visible(False)
        para(fig,.28,'Weekly conversion lift declined during the trial',f'{trend} The two-sided Welch test compares individual users’ eight-week linear slopes by assignment.')
        para(fig,.145,'Weeks 7 and 8 remain uncertain','Both weekly intervals include zero. The estimates support a narrowing advantage over the trial. They leave the size and direction of the final-week effect uncertain.')
        finish(pdf,fig)
        fig=page('04  /  Experiment detail','Effects per assigned user','Sources: sql/users.sql, src/experiment.py and docs/data_dictionary.md    |    4')
        rows=[]
        for label,key in [('Night orders','night_orders'),('Day orders','day_orders'),('Total orders','post_orders'),('All, shifts held fixed','post_variable_margin'),('Night, shifts held fixed','night_variable_margin'),('Night, accounting view','night_margin'),('All, accounting view','post_margin')]:
            r=e.loc[key]
            rows.append([label,f'{r.control:.2f}',f'{r.free_delivery:.2f}',f'{r.effect:+.2f}',f'{r.low:+.2f} to {r.high:+.2f}'])
        ax=fig.add_axes([.09,.51,.82,.28]); ax.axis('off')
        tab=ax.table(cellText=rows,colLabels=['Outcome','Control','Free fee','Difference','95% CI'],colWidths=[.31,.14,.14,.16,.25],loc='center',cellLoc='left',colLoc='left')
        tab.auto_set_font_size(False); tab.set_fontsize(9); tab.scale(1,1.8)
        para(fig,.47,'Reading the margin estimates','The waiver reduced all-hours margin by INR 7.75 per assigned user (95% CI -13.93 to -1.57) with shifts held fixed. The accounting view assigns INR 45.70 per control user and INR 52.40 per treatment user to the same schedule. The difference transfers fixed cost between arms.')
        para(fig,.31,'Uncertainty','Intervals for user-level outcomes use Welch standard errors. For gross AOV, the ratio of arm revenue to orders uses a user-clustered delta interval. Conversion uses a two-proportion test. Full precision and p-values are in experiment.csv.')
        para(fig,.175,'Trend model and eight-week sensitivity',f'The user-level slope test (p={slope.p:.1e}) is primary because users were randomized. The eight-point weekly regression is the conservative check. Its linear slope is {100*check.slope:.3f} pp/week (95% CI {100*check.low:.3f} to {100*check.high:.3f}, p={check.p:.4f}, 6 df). This check assumes independent weekly residuals.')
        finish(pdf,fig)
        fig=page('05  /  Cost sensitivity','Night margin under four scenarios','Source: sql/goods_margin_sensitivity.sql and data/raw/cost_sheet.json   |   5')
        para(fig,.79,'Source of the base case',citation)
        ax=fig.add_axes([.09,.46,.82,.20]); ax.axis('off')
        pdf_rows=[[label.replace(' (not economically meaningful)','\n(not economically meaningful)'),*values] for label,*values in sensitivity]
        tab=ax.table(cellText=pdf_rows,colLabels=titles,colWidths=[.38,.20,.21,.21],loc='center',cellLoc='left',colLoc='left')
        tab.auto_set_font_size(False); tab.set_fontsize(9); tab.scale(1,2.0)
        fig.text(.09,.683,'INR per delivered night order, all cities and all eight post-launch weeks',fontsize=10,color=INK)
        para(fig,.42,'When the conclusion changes',conclusion)
        para(fig,.25,'What stays fixed','Each scenario uses actual collected fees, rider and packaging expenses, and the same store-night schedule. Only the share of merchandise sales retained after discounts and linked refunds changes.')
        finish(pdf,fig)
        weekly_page(pdf)
        proxy_page(pdf)
        fig=page('08  /  Business questions','Answers to the twelve questions','Source: answers.md   |   8')
        fig.text(.09,.795,'Answers use the brief definitions. SQL and assumptions are in answers.md.',fontsize=10,color=INK)
        records=[line.strip('|').split('|') for line in Path('answers.md').read_text().splitlines() if line.startswith('| ') and line.split('|')[1].strip().isdigit()]
        assert len(records)==12
        y=.755
        for record in records:
            slot,question,answer,*_= [v.strip() for v in record]
            question={'1':'Delivered orders after cleaning','2':'Net GMV by city','3':'Night order share',
                      '4':'Night and day AOV','5':'Night and day on-time','6':'Night and day contribution',
                      '7':'Lowest city night contribution','8':'Night customer repeat','9':'Refund share',
                      '10':'Duplicate rows removed','11':'Raw UTC rows','12':'Night orders per assigned user'}[slot]
            wrapped=fill(answer,85)
            fig.text(.09,y,f'{slot}. {question}',fontsize=10,weight='bold',color=TEAL,va='top')
            fig.text(.12,y-.021,wrapped,fontsize=8.5,color=INK,va='top',linespacing=1.15)
            y-=.054+.014*wrapped.count('\n')
        finish(pdf,fig)
        fig=page('09  /  Randomisation','Assignment and pre-launch checks','Sources: assignment.csv, experiment.csv, time_check.csv and cleaning_log.csv   |   9')
        assignment=load('assignment')
        rows=[[r.city,r.control,r.free_delivery,f'{r.chi_square:.3f}',f'{r.p:.3f}'] for r in assignment.itertuples()]
        grid(fig,[.08,.61,.84,.15],['City','Control','Free delivery','Chi-square','p'],rows,[.25,.18,.21,.18,.18],9,1.6)
        fig.text(.09,.79,'Sample-ratio tests against equal allocation (one degree of freedom).',fontsize=10)
        pre=e.loc['pre_orders']; aov=e.loc['Pre AOV']; did=e.loc['day_change']
        before=t[t.week<=0]
        dual=int(load('cleaning_log').set_index('issue').loc['Multiple experiment arms','rows_affected'])
        para(fig,.56,'Pre-launch balance',f'Orders per assigned user were {pre.control:.3f} in control and {pre.free_delivery:.3f} in treatment (p={pre.p:.3f}). Gross AOV was INR {aov.control:.2f} and {aov.free_delivery:.2f}, respectively (user-clustered ratio test, p={aov.p:.3f}). There were {before.night_orders.sum():,} night deliveries among {before.orders.sum():,} pre-launch deliveries. Both arms had zero night share, so a night-share test is uninformative.')
        para(fig,.38,'Assignment integrity',f'{dual} users appeared in both arms. No reassignment or exclusions were needed. None of the sample-ratio or testable baseline checks failed at the 5% level. Balance on unmeasured covariates is unknown.')
        para(fig,.23,'Difference in differences',f'Compare each assigned user’s change in daytime order count across the two eight-week windows. Treatment minus control change was {effect(did)} orders per user (Welch p={did.p:.3f}). The interval allows a small shift in either direction.')
        finish(pdf,fig)
        fig=page('10  /  Novelty and daytime demand','Night order volumes converged','Sources: sql/night_volume.sql, sql/bonus_a.sql and report/experiment.csv   |   10')
        weekly=load('night_volume').pivot(index='study_week',columns='experiment_group',values='orders')
        ax=fig.add_axes([.14,.54,.73,.23])
        for arm,label,color in [('control','Control',INK),('free_delivery','Free delivery',TEAL)]:
            ax.plot(weekly.index,weekly[arm],marker='o',label=label,color=color)
        ax.legend(frameon=False)
        ax.set(xlabel='Study week',ylabel='Delivered night orders',xticks=weekly.index)
        ax.spines[['top','right']].set_visible(False)
        bonus=load('bonus_a').set_index('cohort')
        active=bonus.loc['Night active']; other=bonus.loc['Other users']
        itt=bonus.loc['Post-launch ITT']; did=bonus.loc['Pre/post DiD']
        baseline=bonus.loc['free_delivery','pre_day_per_user']-bonus.loc['control','pre_day_per_user']
        para(fig,.46,'Daytime orders by subsequent night activity',
             f'The {int(active.users):,} night-active users averaged {active.pre_day_per_user:.3f} daytime orders before launch and {active.post_day_per_user:.3f} after. Other users averaged {other.pre_day_per_user:.3f} and {other.post_day_per_user:.3f}. Night activity is measured after assignment, so this split is descriptive and subject to selection.')
        para(fig,.275,'Randomized daytime effects',
             f'Post-launch ITT was {itt.effect:+.3f} daytime orders per assigned user (95% CI {itt.low:+.3f} to {itt.high:+.3f}). Pre/post difference-in-differences was {did.effect:+.4f} (95% CI {did.low:+.3f} to {did.high:+.3f}). The treatment arm started {abs(baseline):.4f} orders per user below control, which explains the gap.')
        restricted=bonus.loc['Pre/post DiD, any delivery']
        para(fig,.135,'Sensitivity to excluding zero-order users',
             f'Restricting to users with any delivery gives {restricted.effect:+.4f} (95% CI {restricted.low:+.3f} to {restricted.high:+.3f}). The restriction can select on post-launch behavior.')
        finish(pdf,fig)
        forecast_page(pdf)
        forecast_sensitivity_page(pdf)
        ai_judgment_page(pdf)
    combined=PdfWriter()
    combined.append(findings)
    combined.append(OUT/'cfo_memo.pdf')
    combined.write(OUT/'findings.pdf')
    combined.close()
    pages=PdfReader(OUT/'findings.pdf').pages
    assert len(pages)==14 and pages[-1].extract_text()==PdfReader(OUT/'cfo_memo.pdf').pages[0].extract_text()
    row=load('worked_order').iloc[0]
    notes=f"""# Walkthrough
## Why normalize before deduplication?
Convert UTC timestamps to IST and standardize city names before comparing records. This lets one delivery logged in two representations count once. After removing exact copies, normalization collapses 2,569 additional rows. City spelling variants contribute to that count. Use creation time to place each delivery in its hour band.
## Worked delivery {row.order_id}
Store {row.store_id} fulfilled {row.shift_orders} night deliveries on {row.service_date}. Its INR {row.shift_cost:,.2f} shift therefore contributed INR {row.shift_cost/row.shift_orders:.2f} of cost to this delivery.

{row.city}, {row.placed_ist} IST. All amounts below are INR. See [worked order](../report/worked_order.csv).

1. Subtract the {row.discount:.2f} discount and {row.refund:.2f} linked refund from the {row.gmv:.2f} basket to get {row.gmv-row.discount-row.refund:.2f} in net goods sales.
2. Retain 22% of net goods sales ({row.goods_revenue:.2f}) and add the collected fee ({row.delivery_fee:.2f} after the waiver).
3. Deduct rider cost ({row.rider_cost:.2f}) and packaging ({row.packaging:.2f}) to get {row.variable_margin:.2f} before shifts.
4. Deduct this order's share of the store shift ({row.allocated_fixed:.2f}) to get {row.margin:.2f} in refund-adjusted contribution. Q6 separately uses the brief definition, which omits refund reversals.
## Average night order waterfall (INR)

All {int(b.orders):,} post-launch night deliveries. Each step divides a network total by delivered orders. Figures round only for display. Source: sql/economics.sql.

| Step | Change | Running amount |
|---|---:|---:|
| Gross basket | +{b.gmv/b.orders:.2f} | {b.gmv/b.orders:.2f} |
| Discount | −{b.discount/b.orders:.2f} | {(b.gmv-b.discount)/b.orders:.2f} |
| Linked refund | −{b.refunds/b.orders:.2f} | {b.net_goods_sales/b.orders:.2f} |
| Cost of goods at the supplied margin | −{(b.net_goods_sales-b.goods_revenue)/b.orders:.2f} | {b.goods_revenue/b.orders:.2f} |
| Reference delivery fee | +{b.reference_fees/b.orders:.2f} | {(b.goods_revenue+b.reference_fees)/b.orders:.2f} |
| Fee waived | −{b.fee_reduction/b.orders:.2f} | {b.revenue/b.orders:.2f} |
| Rider | −{b.rider/b.orders:.2f} | {(b.revenue-b.rider)/b.orders:.2f} |
| Packaging | −{b.packaging/b.orders:.2f} | {b.before_fixed/b.orders:.2f} |
| Store shift | −{b.allocated/b.orders:.2f} | {b.contribution/b.orders:.2f} |

## How could the experiment be wrong?
- SRM and baseline selection: check report/assignment.csv city and overall, plus pre_orders and pre_gmv in experiment.csv. Equal counts do not prove unobserved balance. Use all assigned users including zero-order users.
- Contamination: no dual-arm IDs or night fee/arm mismatches. Shared households, spillovers and store congestion are unobserved.
- Policy transfer: the trial compares assigned cohorts. The paid forecast assumes formerly waived users behave like controls, since nobody in the trial had the waiver withdrawn.
- Novelty: weekly conversion slope declines. There is no follow-up beyond eight weeks. Weekly intervals are pointwise; primary inference is cumulative night conversion.
- Selection and power: AOV is order-weighted. Resample-equivalent delta inference clusters on user. Conditional baskets may change composition. City slices are smaller and exploratory. Secondary p-values are unadjusted.
- Substitution: day orders show {effect(day)} per assigned user; pre/post daytime difference-in-differences is {effect(e.loc['day_change'])}. Neither resolves small displacement.
- Accounting: fixed shares change with volume and interference. Compare all-hours variable margin at fixed capacity. Cost changes at scale could alter the decision.
- Measurement: delivery duration proxies for on-time, with no actual delivery timestamps, sessions, inventory, ordered items or promo master. Fulfilled-user conversion includes supply failures. Stockout-adjusted demand and offer exposure cannot be identified.
- Source trace: sql/clean.sql, sql/users.sql, sql/weekly.sql, report/cleaning_log.csv, report/time_check.csv and src/experiment.py.
"""
    Path('docs/walkthrough_notes.md').write_text(notes,encoding='utf8')

