"""Extract Stack Overflow's official aggregated JSON and rebuild the top named rows."""
import argparse, csv, json
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen, Request

HERE = Path(__file__).resolve().parent
URL = 'https://survey.stackoverflow.co/2026/technology/data/languages'

class Export(HTMLParser):
    def __init__(self):
        super().__init__()
        self.record = False
        self.fragments = []
    def handle_starttag(self, tag, attrs):
        if tag == 'textarea' and dict(attrs).get('id') == 'export-json':
            self.record = True
    def handle_endtag(self, tag):
        if tag == 'textarea':
            self.record = False
    def handle_data(self, text):
        if self.record:
            self.fragments.append(text)

def main():
    args = argparse.ArgumentParser()
    args.add_argument('--refresh', action='store_true', help='download the official JSON export embedded in the publisher page')
    opts = args.parse_args()
    snapshot = HERE/'stack-overflow-2026-usage.json'
    if opts.refresh:
        parser = Export()
        with urlopen(Request(URL, headers={'User-Agent':'Research data reproducibility'}), timeout=30) as response:
            parser.feed(response.read().decode('utf8'))
        data = json.loads(''.join(parser.fragments))
        snapshot.write_text(json.dumps(data,indent=2,ensure_ascii=False)+'\n')
    data = json.loads(snapshot.read_text())
    assert data['year']=='2026' and data['demographic']['id']=='all-respondents'
    counts = [r['count'] for r in data['data']]
    assert counts == sorted(counts,reverse=True)
    n = data['demographic']['n']
    entries = [(source_row, row) for source_row, row in enumerate(data['data'], 1) if row['response'] != 'Other']
    for count in (20,30):
        with (HERE/f'top-{count}-named.csv').open('w', newline='') as out:
            writer = csv.writer(out)
            writer.writerow(('named_rank','source_row','language','respondents','question_respondents','percent'))
            for rank,(rownum,row) in enumerate(entries[:count],1):
                writer.writerow((rank,rownum,row['response'],row['count'],n,f"{row['pct']*100:.1f}"))
if __name__=='__main__':main()
