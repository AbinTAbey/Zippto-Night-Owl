"""Check published figures and local README links after a rebuild."""
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

import pandas as pd
from pypdf import PdfReader


def normalized(text):
    return ' '.join(text.replace('−','-').split())


def verify_publication(root):
    report = root/'report'
    readme = (root/'README.md').read_text(encoding='utf8')
    urls = set(re.findall(r'\]\(([^ )]+)\)', readme))
    local_links = [urlsplit(url) for url in urls if not urlsplit(url).scheme]
    for url in local_links:
        path = root/unquote(url.path)
        assert path.is_file(), f'Missing README target {url.path}'
        if url.fragment:
            headings = re.findall(r'^#+\s+(.*)$', path.read_text(encoding='utf8'), re.M)
            anchors = {re.sub(r'[^\w -]','',heading.lower()).replace(' ','-') for heading in headings}
            assert url.fragment in anchors, f'Missing README anchor {url.geturl()}'

    combined = PdfReader(report/'findings.pdf').pages
    memo = PdfReader(report/'cfo_memo.pdf').pages
    assert len(combined)==14 and len(memo)==1
    judgment = (root/'docs/ai_judgment.md').read_text(encoding='utf8').removeprefix('# ')
    judgment_page = combined[-2].extract_text()
    body = '\n'.join(line for line in judgment_page.splitlines() if not line.startswith('Source:'))
    assert normalized(judgment) in normalized(body)
    assert normalized(combined[-1].extract_text())==normalized(memo[0].extract_text())
    figures = pd.read_csv(report/'night.csv').set_index('city').loc['All cities']
    trial = pd.read_csv(report/'experiment.csv').set_index('metric').loc['post_variable_margin']
    brief = pd.read_csv(report/'m3_margin.csv').set_index('period').loc['Night','margin']
    readme_text=normalized(readme)
    memo_text=normalized(memo[0].extract_text())
    report_text=normalized(' '.join(page.extract_text() for page in combined[:-1]))
    for value in (f'{figures.pre_fixed_per_order:.2f}',f'{abs(trial.effect):.2f}',
                  f'{trial.low:.2f} to {trial.high:.2f}',f'{brief:.2f}'):
        for name, document in [('README',readme_text),('report',report_text),('memo',memo_text)]:
            assert value in document, f'{name} is missing {value}'
    assert f'{abs(figures.cm_per_order):.2f}' in readme_text
    assert all(f'{figures.cm_per_order:.2f}' in doc for doc in (memo_text,report_text))
    assert all(f'{figures.orders:,.0f}' in doc for doc in (memo_text,report_text))

    answers_page=normalized(combined[7].extract_text())
    answers=(root/'answers.md').read_text(encoding='utf8')
    for line in answers.splitlines():
        fields=line.split('|')
        if len(fields)>4 and fields[1].strip().isdigit():
            assert normalized(fields[3]) in answers_page, f'Q{fields[1].strip()} differs from page 8'
    print(f'Checked {len(local_links)} local README links, headline values, all PDF answers and the one-page memo.')


if __name__=='__main__':
    verify_publication(Path(__file__).resolve().parents[1])
