from pathlib import Path
from textwrap import fill
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import pandas as pd
from pypdf import PdfReader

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
def publish():
    n=load('night').set_index('city')
    total=n.loc['All cities']
    e=load('experiment').set_index('metric')
    conv=e.loc['Night conversion']; var=e.loc['post_variable_margin']
    freq=e.loc['night_orders']; day=e.loc['day_orders']; slope=e.loc['Weekly conversion slope']
    scenarios=load('goods_margin_sensitivity')
    sensitivity=[[r.scenario,f'{r.rate:.0%}',f'{r.before_shift:+.2f}',f'{r.after_shift:+.2f}'] for r in scenarios.itertuples()]
    titles=['Scenario','Goods margin','Before shifts','After shifts']
    citation='data/raw/cost_sheet.json, line 2, sets gross_margin_on_goods to 0.22. Line 5 specifies the revenue formula. Applying the rate to linked refunds is an accounting assumption.'
    conclusion='Night orders cover variable costs in all four scenarios. At goods margins of 18%, 22% and 26%, the network loses money after store shifts. The sign reverses when the literal brief credits every rupee of net merchandise sales and omits the cost of goods sold.'
    heading='## Goods margin sensitivity'
    doc=Path('docs/margin_definition.md')
    body=doc.read_text(encoding='utf8').split(heading)[0].rstrip()
    lines=['','',heading,'',citation,'','Network average in INR per post-launch night delivery. Fees, discounts, refunds, fulfillment costs and the shift schedule are identical across rows.','','| '+' | '.join(titles)+' |','|---|---:|---:|---:|']
    lines+=['| '+' | '.join(record)+' |' for record in sensitivity]
    lines+=['',conclusion,'','Source: `sql/goods_margin_sensitivity.sql`.','']
    doc.write_text(body+'\n'.join(lines),encoding='utf8')
    frequency=f'Free delivery added {freq.effect:.4f} night orders per assigned user (95% CI {freq.low:.4f} to {freq.high:.4f}, p={freq.p:.2e}).'
    trend=f'Weekly conversion lift declined by {abs(slope.effect)*100:.3f} percentage points per week (signed slope {slope.effect*100:.3f}, 95% CI {100*slope.low:.3f} to {100*slope.high:.3f}, p={slope.p:.2e}).'
    def effect(row,scale=1):
        return f'{row.effect*scale:+.2f} (95% CI {row.low*scale:+.2f} to {row.high*scale:+.2f})'
    with PdfPages(OUT/'cfo_memo.pdf') as pdf:
        fig=page('Decision memo   /   CFO','End the blanket night fee waiver','Sources: sql/night.sql, sql/users.sql, sql/weekly.sql & src/experiment.py   |   INR   |   1 / 1')
        para(fig,.802,'Hold expansion. Reassess each store at renewal.',
             'Keep serving orders where the night shift is already paid for. Before renewing a shift, require credible demand to cover its fixed cost. Prioritize Bengaluru for a paid-delivery pilot.')
        para(fig,.662,'1   Orders pay for fulfillment. The shifts lose money.',
             f'Across {total.orders:,.0f} night deliveries, average contribution was INR {total.pre_fixed_per_order:.2f} before store costs and INR {total.cm_per_order:.2f} after them. Stores averaged {total.orders_per_night:.1f} orders per night against {total.break_even:.1f} needed at the observed mix.')
        para(fig,.523,'2   The waiver reduced contribution per assigned user.',
             f'{frequency} Over eight weeks, the all-hours contribution effect was INR {effect(var)} per assigned user with shifts held fixed.')
        para(fig,.383,'3   The weekly conversion advantage narrowed.',
             f'{trend} Across the full trial, the conversion difference was {effect(conv,100)} percentage points.')
        para(fig,.237,'What would change the decision',
             'Reopen expansion if paid deliveries repeatedly cover each proposed shift and service quality holds. Reconsider the waiver if a longer randomized follow-up shows positive all-hours contribution. Shift avoidability, inventory availability and retention beyond the trial remain unknown.')
        finish(pdf,fig)
    assert len(PdfReader(OUT/'cfo_memo.pdf').pages)==1
    with PdfPages(OUT/'findings.pdf') as pdf:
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
        ax=fig.add_axes([.22,.55,.62,.23]); cities=n.drop('All cities')
        ax.barh(cities.index,cities.cm_per_order,color=RUST);ax.barh(cities.index,cities.pre_fixed_per_order,color=TEAL)
        ax.axvline(0,color=INK,lw=.7);ax.set_xlabel('INR per night order'); ax.spines[['top','right']].set_visible(False)
        fig.text(.22,.50,'Rust: after store costs      Teal: before store costs',fontsize=9,color=INK)
        para(fig,.45,'The operating gap',f'Night contribution totaled INR {total.total_margin:,.0f}. Bengaluru came closest at INR {cities.loc["Bengaluru","cm_per_order"]:.2f} per order. At 25% lower fixed costs the network would still lose INR {abs(total.lower_cost_cm):.2f} per order. At 25% higher costs the loss would reach INR {abs(total.higher_cost_cm):.2f}.')
        b=load('economics').query("band=='00-04'").sum(numeric_only=True)
        para(fig,.292,'Where the money goes',f'Gross GMV of INR {b.gmv:,.0f}, less discounts of {b.discount:,.0f} and refunds of {b.refunds:,.0f}, yields net goods sales. Retain 22% and add INR {b.collected_fees:,.0f} in fees after waivers of {b.fee_reduction:,.0f}. Deduct INR {b.rider:,.0f} for riders, {b.packaging:,.0f} for packaging and {b.allocated:,.0f} for store shifts.')
        para(fig,.133,'Accounting boundary','Refunds reverse goods sales at the goods margin rate. The cost sheet excludes corporate overhead. Complete city and hour-band bridges are in economics.csv.')
        finish(pdf,fig)
        fig=page('03  /  Randomized trial','More night orders, lower margin','Sources: sql/users.sql, sql/weekly.sql, src/experiment.py and report/assignment.csv    |    3')
        para(fig,.80,'Primary endpoint: any night delivery',f'Control conversion was {conv.control:.2%} and free delivery conversion was {conv.free_delivery:.2%}. The difference of {effect(conv,100)} percentage points includes zero (p={conv.p:.3f}). All assigned users enter each arm denominator.')
        para(fig,.655,'Frequency, basket size and substitution',f'{frequency} Night gross AOV changed by INR {effect(e.loc["Night AOV"])}. Day orders per user changed by {effect(day)}.')
        weekly=e.loc[[f'Week {w}' for w in range(1,9)]]
        ax=fig.add_axes([.16,.354,.70,.15])
        ax.errorbar(range(1,9),weekly.effect*100,yerr=[(weekly.effect-weekly.low)*100,(weekly.high-weekly.effect)*100],fmt='o-',color=TEAL,capsize=3)
        ax.axhline(0,color=INK,lw=.7);ax.set(xlabel='Week since launch',ylabel='Lift (pp), 95% CI');ax.spines[['top','right']].set_visible(False)
        para(fig,.28,'Weekly conversion lift declined during the trial',f'{trend} The two-sided Welch test compares individual users’ eight-week linear slopes by assignment.')
        para(fig,.145,'Interpretation','Weekly contrasts are exploratory. The confidence interval for all-hours variable contribution excludes zero on the loss side. Stockouts, interference and outcomes beyond eight weeks are unobserved.')
        finish(pdf,fig)
        fig=page('04  /  Experiment detail','Effects per assigned user','Sources: sql/users.sql, src/experiment.py and docs/data_dictionary.md    |    4')
        rows=[]
        for label,key in [('Night orders','night_orders'),('Day orders','day_orders'),('Total orders','post_orders'),('Night margin (INR)','night_margin'),('Total margin (INR)','post_margin'),('Total before fixed (INR)','post_variable_margin')]:
            r=e.loc[key]
            rows.append([label,f'{r.control:.2f}',f'{r.free_delivery:.2f}',f'{r.effect:+.2f}',f'{r.low:+.2f} to {r.high:+.2f}'])
        ax=fig.add_axes([.09,.51,.82,.28]); ax.axis('off')
        tab=ax.table(cellText=rows,colLabels=['Outcome','Control','Free fee','Difference','95% CI'],colWidths=[.31,.14,.14,.16,.25],loc='center',cellLoc='left',colLoc='left')
        tab.auto_set_font_size(False); tab.set_fontsize(9); tab.scale(1,1.8)
        para(fig,.47,'Reading the margin estimates','Total margin includes all hours and each order’s share of its store shift. Before-fixed margin holds the schedule constant. Both measures decline under free delivery. Estimates compare users by original randomized assignment, including users with zero orders.')
        para(fig,.31,'Uncertainty','Intervals for user-level outcomes use Welch standard errors. For gross AOV, the ratio of arm revenue to orders uses a user-clustered delta interval. Conversion uses a two-proportion test. Full precision and p-values are in experiment.csv.')
        para(fig,.155,'Original business questions pending','The archive contains no questions file. The twelve slots in answers.md are reserved for the original wording. No substitute questions or answers have been inferred.')
        finish(pdf,fig)
        fig=page('05  /  Cost sensitivity','Night margin under four scenarios','Source: sql/goods_margin_sensitivity.sql and data/raw/cost_sheet.json   |   5')
        para(fig,.79,'Source of the base case',citation)
        ax=fig.add_axes([.09,.46,.82,.20]); ax.axis('off')
        tab=ax.table(cellText=sensitivity,colLabels=titles,colWidths=[.38,.20,.21,.21],loc='center',cellLoc='left',colLoc='left')
        tab.auto_set_font_size(False); tab.set_fontsize(10); tab.scale(1,1.8)
        fig.text(.09,.683,'INR per delivered night order, all cities and all eight post-launch weeks',fontsize=10,color=INK)
        para(fig,.42,'When the conclusion changes',conclusion)
        para(fig,.25,'What stays fixed','Each scenario uses actual collected fees, rider and packaging expenses, and the same store-night schedule. Only the share of merchandise sales retained after discounts and linked refunds changes.')
        finish(pdf,fig)
    row=load('worked_order').iloc[0]
    notes=f"""# Walkthrough
## Why normalize before deduplication?
Equivalent app and legacy records differ by 05:30 on their raw clocks. Removing exact repeats alone leaves 2,569 semantic extras. Normalize city and time, collapse identical business fields, then require unique IDs. Across the launch boundary, creation-time night orders rise from zero to {total.orders:,.0f}. Delivery crossing midnight never switches the cohort.
## Worked delivery {row.order_id}
Store {row.store_id} fulfilled {row.shift_orders} night deliveries on {row.service_date}. Its INR {row.shift_cost:,.2f} shift therefore contributed INR {row.shift_cost/row.shift_orders:.2f} of cost to this delivery.

{row.city}, {row.placed_ist} IST. Gross {row.gmv:.2f} less discount {row.discount:.2f} less linked refund {row.refund:.2f} yields net goods sales {row.gmv-row.discount-row.refund:.2f}. Multiply by 22% for {row.goods_revenue:.2f}. Reference fee {row.reference_fee:.2f} less waiver {row.fee_difference:.2f} yields collected fee {row.delivery_fee:.2f}. Deduct rider {row.rider_cost:.2f} and packaging {row.packaging:.2f} for {row.variable_margin:.2f} before fixed costs. Charge {row.allocated_fixed:.2f} for its share of the shift: contribution {row.margin:.2f}. Full precision is retained until display. See report/worked_order.csv.
## How could the experiment be wrong?
- SRM and baseline selection: check report/assignment.csv city and overall, plus pre_orders and pre_gmv in experiment.csv. Equal counts do not prove unobserved balance. Use all assigned users including zero-order users.
- Contamination: no dual-arm IDs or night fee/arm mismatches. Shared households, spillovers and store congestion are unobserved.
- Novelty: weekly conversion slope declines. There is no follow-up beyond eight weeks. Weekly intervals are pointwise; primary inference is cumulative night conversion.
- Selection and power: AOV is order-weighted. Resample-equivalent delta inference clusters on user. Conditional baskets may change composition. City slices are smaller and exploratory. Secondary p-values are unadjusted.
- Substitution: day orders show {effect(day)} per assigned user; pre/post daytime difference-in-differences is {effect(e.loc['day_change'])}. Neither resolves small displacement.
- Accounting: fixed shares change with volume and interference. Compare all-hours variable margin at fixed capacity. Cost changes at scale could alter the decision.
- Measurement: delivery duration proxies for on-time, with no actual delivery timestamps, sessions, inventory, ordered items or promo master. Fulfilled-user conversion includes supply failures. Stockout-adjusted demand and offer exposure cannot be identified.
- Source trace: sql/clean.sql, sql/users.sql, sql/weekly.sql, report/cleaning_log.csv, report/time_check.csv and src/experiment.py.
"""
    Path('docs/walkthrough_notes.md').write_text(notes,encoding='utf8')

