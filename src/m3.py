"""Run official questions against the cleaned data and export answers."""
from pathlib import Path
import duckdb

QUESTIONS = [
    'How many delivered orders remain after cleaning?',
    'Net GMV by city since launch, ranked.',
    'Share of orders since launch that are night orders.',
    'Average GMV of night and day orders since launch.',
    'On-time percentage for night and day orders since launch.',
    'Contribution per night and day order since launch.',
    'City with the most negative contribution per night order.',
    'Share of night customers placing two or more night orders.',
    'Refunded GMV as a share of GMV for night and day.',
    'How many duplicate order rows were removed?',
    'How many raw rows have UTC timestamps?',
    'Night orders per assigned user by arm and percentage lift.',
]
ASSUMPTIONS = [
    'Delivered, non-test parent orders across the full period.',
    'Parent-date attribution. GMV less linked refunds.',
    'IST creation time, midnight inclusive to 04:00 exclusive.',
    'Gross basket value, before discounts and refunds.',
    'Delivered minutes at or below promised minutes.',
    '22% × (GMV − discount) plus fee, less rider, packaging and all scheduled night shifts. Excludes refund reversal. The refund-adjusted view is INR -24.36 per night order.',
    'Same unadjusted-for-refunds contribution as Q6, with city shift costs.',
    'Two or more night orders divided by night-active customers. Alternative counts two or more orders at any hour among night-active customers.',
    'Absolute linked refunds divided by gross GMV, attributed to parent date.',
    'Exact duplicates plus additional rows removed after city and time normalization.',
    'Raw rows with explicit UTC Z suffix, including duplicates.',
    'All assigned users, including zero-order users. Lift is treatment/control minus one.',
]


def format_answer(i, rows):
    if i==1:
        answer=f'{rows[0][0]:,}'
    elif i==2:
        answer=', '.join(f'{city} {value:,.2f}' for city,value in rows)
    elif i==3:
        answer=f'{rows[0][0]:.2%}'
    elif i in (4,5,9):
        answer=', '.join(f'{label} {value:,.2f}' if i==4 else f'{label} {value:.2%}' for label,value in rows)
    elif i==6:
        answer=', '.join(f'{label} {margin:.2f} (before shifts {before:.2f})' for label,_,before,margin in rows)
    elif i==7:
        answer=f'{rows[0][0]} {rows[0][1]:.2f}'
    elif i==8:
        answer=f'{rows[0][0]:.2%}, alternative any-hour repeat {rows[0][1]:.2%}'
    elif i in (10,11):
        answer=f'{int(rows[0][0]):,}'
    else:
        treatment,control,lift=rows[0]
        answer=f'{treatment:.4f} vs {control:.4f}, lift {lift:.2%}'
    return answer


def build_answers(db):
    lines=['# Business questions', '',
           '| Slot | Question | Answer | SQL | Assumptions |',
           '|---:|---|---|---|---|']
    for i,(question,assumption) in enumerate(zip(QUESTIONS,ASSUMPTIONS,strict=True),1):
        path=Path(f'sql/m3/q{i:02}.sql')
        rows=db.execute(path.read_text(encoding='utf8')).fetchall()
        if i==6:
            import pandas as pd
            pd.DataFrame(rows,columns=['period','orders','before_shift','margin']).to_csv('report/m3_margin.csv',index=False)
        answer=format_answer(i,rows)
        lines.append(f'| {i} | {question} | {answer} | [q{i:02}]({path.as_posix()}) | {assumption} |')
    Path('answers.md').write_text('\n'.join(lines)+'\n',encoding='utf8')


if __name__=='__main__':
    with duckdb.connect() as connection:
        build_answers(connection)
