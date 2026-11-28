"""Audit shared reader navigation and the published papers. Requires pypdf."""
import re
import json
from pathlib import Path
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[4]
SECTIONS = ('Performance comparisons', 'Source and package usage', 'Version and installation',
            'How it works', 'Verification and tests', 'Benchmarks and reproduction', 'Related work')
GUIDE_SECTIONS = ('Overview and API', 'Source usage', 'Local package usage', 'Tests', 'Version and registry')
LANGUAGES = {'python': 'Python', 'java':'Java', 'rust':'Rust', 'ruby':'Ruby', 'cpp':'C++'}


def check():
    total = 0
    for proof in sorted(ROOT.glob('*/*/*.lean')):
        leaf = proof.parent
        readme = (leaf/'README.md').read_text()
        assert re.findall(r'^## (.+)$', readme, re.M) == list(SECTIONS), leaf
        assert '](python/paper/readme-comparison.png)' in readme, leaf
        assert (leaf/'python/paper/readme-comparison.png').stat().st_size > 1000
        pdf, = leaf.glob('*.pdf')
        pages = [page.extract_text() for page in PdfReader(pdf).pages]
        assert all(t in pages[0] for t in ['Research question','Verified result','Worked example']), pdf
        assert 'Cost, scope and experiment' in pages[1] and 'Paired comparison'.upper() in pages[2], pdf
        languages = [language for language in LANGUAGES if (leaf/language).is_dir()]
        for page, language in enumerate(languages,3):
            assert LANGUAGES[language]+' performance' in pages[page], (pdf,page+1)
            guide = (leaf/language/'README.md').read_text()
            headings = re.findall(r'^## (.+)$', guide, re.M)
            assert [h for h in headings if h in GUIDE_SECTIONS] == list(GUIDE_SECTIONS),(leaf,language,headings)
        audit=json.loads((leaf/'python/paper/eligibility.json').read_text())
        assert 'Which implementations qualify?' in '\n'.join(pages), pdf
        if leaf.name == 'rank-raster-profile':
            assert 'Python and Ruby runtime sensitivity' in pages[-3], pdf
            assert 'PyPy on a 15-minute taxi grid' in pages[-2], pdf
            assert 'Original comparison and qualification test' in pages[-2], pdf
            assert 'Ruby bindings on a one-minute taxi grid' in pages[-1], pdf
        else:
            assert 'Python and Ruby runtime sensitivity' in pages[-1], pdf
        assert set(audit['qualified'])==set(audit['versions']), leaf
        for language,item in audit['entries'].items():
            guide = (leaf/language/'README.md').read_text()
            assert [h for h in re.findall(r'^## (.+)$',guide,re.M) if h in GUIDE_SECTIONS] == list(GUIDE_SECTIONS),(leaf,language)
            assert item['reason'] in readme, (leaf, language)
            assert (language in audit['qualified'])==(item['status']=='Qualified'), (leaf, language)
        if 'go' in audit['entries']:
            assert any('Go performance' in page for page in pages), pdf
        if leaf.parent.name == 'sorting':
            assert any('Public sorting benchmarks' in page for page in pages), pdf
            assert any('The same PBBS inputs across languages' in page for page in pages), pdf
            assert '](python/paper/public-workloads.png)' in readme, leaf
            assert (leaf/'python/paper/public-workloads.png').stat().st_size > 1000
        if leaf.parent.name == 'intervals':
            assert any('Capacity queries on recorded events' in page for page in pages), pdf
            older = leaf.name in {'phase-window-counter', 'anchor-mask-counter'}
            if older:
                assert '](python/paper/public-workloads.png)' in readme, leaf
            else:
                assert (leaf/'python/paper/comparisons.csv').is_file(), leaf
        if 'swift' in audit['entries']:
            assert any('Swift and JavaScript on meter timestamps' in page for page in pages),pdf
        print(f'{leaf.relative_to(ROOT)}: {len(pages)} pages, {len(audit['entries'])} language guides')
        total += len(pages)
    print(f'Checked {total} pages of canonical papers.')


if __name__ == '__main__':
    check()
