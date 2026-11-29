"""Audit shared reader navigation and the published papers. Requires pypdf."""
import re
import json
from pathlib import Path
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[4]
APPLICATION = 'What problem does this solve?'
APPLICATION_LINK = '](../README.md#what-problem-does-this-solve)'
SECTIONS = (APPLICATION, 'Performance comparisons', 'Source and package usage', 'Version and installation',
            'How it works', 'Verification and tests', 'Benchmarks and reproduction', 'Related work')
GUIDE_SECTIONS = ('Overview and API', 'Source usage', 'Local package usage', 'Tests', 'Version and registry')
LANGUAGES = {'python': 'Python', 'java':'Java', 'rust':'Rust', 'ruby':'Ruby', 'cpp':'C++'}


def check():
    total = 0
    # Readers may enter through the paper, the study or a language package.
    # Check those entry points for discovery notes as well as full studies.
    for pdf in sorted(ROOT.glob('*/*/*.pdf')):
        leaf = pdf.parent
        readme = (leaf / 'README.md').read_text()
        headings = re.findall(r'^## (.+)$', readme, re.M)
        assert headings and headings[0] == APPLICATION, leaf
        paper = PdfReader(pdf)
        assert APPLICATION in paper.pages[0].extract_text(), pdf
        total += len(paper.pages)
        pilot = leaf / 'pilot.json'
        if pilot.is_file():
            port = Path(json.loads(pilot.read_text())['evidence']).parts[0]
            guide = leaf / port / 'README.md'
            assert APPLICATION_LINK in guide.read_text(), guide
    # Discovery notes have their own protocol. This format applies to the full, multi-port studies.
    for manifest in sorted(ROOT.glob('*/*/python/paper/eligibility.json')):
        leaf = manifest.parents[2]
        assert len(list(leaf.glob('*.lean'))) == 1, leaf
        readme = (leaf/'README.md').read_text()
        audit = json.loads(manifest.read_text())
        if audit.get('paper_format') == 'compact-confirmation':
            pdf, = leaf.glob('*.pdf')
            pages = [page.extract_text() for page in PdfReader(pdf).pages]
            assert len(pages) >= 2 and all(t in pages[0] for t in (APPLICATION, 'Worked example', 'Verified result'))
            assert 'Cost, scope and experiment' in pages[1] and 'Proof and checks' in pages[1]
            assert set(audit['versions']) == set(audit['qualified'])
            for language in audit['qualified']:
                guide = (leaf/language/'README.md').read_text()
                assert APPLICATION_LINK in guide and '## Local package usage' in guide
            continue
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
        assert 'Which implementations qualify?' in '\n'.join(pages), pdf
        assert 'Native platform verification' in pages[-1], pdf
        assert 'Original work: CC0 1.0 Universal' in pages[0], pdf
        assert 'Choosing an implementation' in pages[-1], pdf
        assert ('SPEED  /  SCOPED LANGUAGE RELEASES' if audit['qualified'] else 'SPEED  /  RESEARCH ONLY') in pages[0], pdf
        assert readme.index('<!-- performance-verdict -->') < readme.index('## Performance comparisons'), leaf
        prior = pages[:-1]
        if leaf.name == 'rank-raster-profile':
            assert 'Python and Ruby runtime sensitivity' in prior[-3], pdf
            assert 'PyPy on a 15-minute taxi grid' in prior[-2], pdf
            assert 'Original comparison and qualification test' in prior[-2], pdf
            assert 'Ruby bindings on a one-minute taxi grid' in prior[-1], pdf
        elif leaf.name == 'exact-slot-sort':
            assert 'Python and Ruby runtime sensitivity' in prior[-3], pdf
            assert 'Exact Slot Sort on .NET' in prior[-2], pdf
            assert 'The public benchmark and the proof' in prior[-1], pdf
        else:
            assert 'Python and Ruby runtime sensitivity' in prior[-1], pdf
        assert set(audit['qualified'])==set(audit['versions']), leaf
        for language,item in audit['entries'].items():
            guide = (leaf/language/'README.md').read_text()
            assert APPLICATION_LINK in guide, (leaf, language)
            assert [h for h in re.findall(r'^## (.+)$',guide,re.M) if h in GUIDE_SECTIONS] == list(GUIDE_SECTIONS),(leaf,language)
            marker = '<!-- performance-verdict -->'
            end = '<!-- /performance-verdict -->'
            assert guide.count(marker) == guide.count(end) == 1, (leaf, language)
            assert guide.index(marker) < guide.index(end) < guide.index('## Overview and API') < guide.index('### Install from GitHub'), (leaf, language)
            verdict = guide.split(marker)[1].split(end)[0]
            assert '[!IMPORTANT]' in verdict and verdict.count('](') >= 2, (leaf, language)
            assert 'native-platforms.svg' in guide and f'{language}/README.md#install-from-github' in readme, (leaf, language)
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
    print(f'Checked {total} pages across the full studies and discovery papers.')


if __name__ == '__main__':
    check()
