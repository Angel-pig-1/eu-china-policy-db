#!/usr/bin/env python3
"""Canonical 9-category academic-genre taxonomy for CEA archive (01-09).

Splits academic papers into Chinese (05) and Foreign-language (06), eliminates
fragmented historical buckets (e.g., standalone '航天法'), and preserves the
original subject label inside `topic` and `tags` for cross-search.
"""
import re

GENRE_DEFS = {
    '01': '法律法规与条约',
    '02': '官方政策文件',
    '03': '会议公报与纪要',
    '04': '领导讲话与声明',
    '05': '中文学术论文',
    '06': '外语学术论文',
    '07': '智库报告与社会评论',
    '08': '法律实务与案例资料',
    '09': '公开数据与索引',
}

GENRE_ORDER = ['01', '02', '03', '04', '05', '06', '07', '08', '09']

_RE_CJK = re.compile(r'[\u4e00-\u9fff]')
_RE_FOREIGN_INST = re.compile(
    r'(arxiv|bis\b|eui\b|ecb\b|bruegel|springer|elsevier|wiley|taylor|cambridge|'
    r'oxford|ssrn|routledge|journal of|working paper|law review|frontiers|'
    r'zeitschrift|political science|energy policy|senedd)',
    re.I,
)
_RE_MEETING = re.compile(
    r'(公报|communiqu[eé]|council conclusions|european council conclusions|结论|'
    r'纪要|minutes|会议记录|峰会联合声明|峰会新闻稿|joint statement.*summit|'
    r'joint statement.*council|联合声明\(20\d{2}|ttc.*联合声明|'
    r'欧盟理事会.*结论|欧洲理事会.*结论|中欧峰会|leaders meeting press release|'
    r'首届联合声明|ministerial statement|roundtable summary)',
    re.I,
)
_RE_TREATY_LAW = re.compile(
    r'(条约|公约|协定|条例|指令|法律|法案|决定|规则|'
    r'regulation|directive|treaty|convention|agreement|act\b|protocol|statute|decree|'
    r'constitution|code\b|legislation|decision\b)',
    re.I,
)
_RE_ACADEMIC = re.compile(
    r'(arxiv|working paper|journal|university|law review|research paper|'
    r'博士|硕士|学位论文|学报|法学|经济研究|国际问题研究|欧洲研究|世界经济|外交评论)',
    re.I,
)
_RE_SPEECH = re.compile(
    r'(讲话|致辞|演讲|发言|开幕声明|keynote|speech|remarks|address|statement after summit)',
    re.I,
)
_RE_THINK_TANK = re.compile(
    r'(bruegel|merics|ecfr|ceps|epc|csis|stimson|carnegie|chatham|espi|brookings|rand|'
    r'policy brief|briefing|commentary|analysis|outlook|yearbook|review|audit|report)',
    re.I,
)
_RE_DATA = re.compile(r'(数据集|dataset|statistics|清单索引|索引表|index\b)', re.I)


def is_chinese_paper(item):
    """Distinguish Chinese-language academic papers (05) from foreign-language (06)."""
    lang = str(item.get('lang') or '').lower()
    if lang.startswith('zh') or 'cn' in lang:
        return True
    if lang.startswith(('en', 'fr', 'de', 'es', 'it', 'pt', 'nl', 'pl', 'ru')):
        return False
    orig = str(item.get('originalTitle') or '').strip()
    title = str(item.get('title') or '').strip()
    fname = str(item.get('file') or '').split('/')[-1]
    inst = str(item.get('inst') or '').strip()
    tags_s = ' '.join(str(x) for x in (item.get('tags') or []))
    cat = str(item.get('cat') or '')
    if 'cnki' in fname.lower() or '知网' in (inst + tags_s + cat):
        return True
    if orig and not _RE_CJK.search(orig) and len(orig) > 10:
        return False
    if _RE_FOREIGN_INST.search(inst + ' ' + fname):
        return False
    cleaned_fname = re.sub(r'^(CNKI|STD|LONGTERM|LAW|ERA|LEAD|TT|EU)_?', '', fname, flags=re.I)
    if _RE_CJK.search(cleaned_fname) and not re.search(r'[A-Za-z]{6,}', cleaned_fname):
        return True
    if _RE_CJK.search(title) and not re.search(r'[A-Za-z]{12,}', title + ' ' + fname):
        return True
    if _RE_CJK.search(title) and len(_RE_CJK.findall(title)) > 8 and not _RE_FOREIGN_INST.search(inst):
        return True
    return False


def classify_genre(item):
    """Return canonical (coll_code, coll_name) for a library item."""
    t = str(item.get('type') or '').strip()
    cat = str(item.get('cat') or '').strip()
    title = str(item.get('title') or '').strip()
    orig = str(item.get('originalTitle') or '').strip()
    inst = str(item.get('inst') or '').strip()
    fmt = str(item.get('fmt') or '').strip().lower()
    combined = f'{title} {orig} {cat} {inst}'

    # 09: Public datasets & indexes
    if t in ('公开数据集', '清单索引') or fmt in ('csv', 'json', 'xlsx', 'zip'):
        return '09', GENRE_DEFS['09']

    # 08: ERA / case-law practical legal training materials
    if t == '法律研究资料':
        return '08', GENRE_DEFS['08']

    # 03: Meeting communiqués, council conclusions, summit joint statements
    if t in ('智库公报', '会议纪要', '会议记录', '峰会公报'):
        return '03', GENRE_DEFS['03']
    if t in ('官方文件', '政策文件', '专题文献', '部长声明', '主席声明') and _RE_MEETING.search(f'{title} {orig}'):
        if '官方公报' not in title and '条例' not in title and '法案' not in title and '网络安全法' not in title:
            return '03', GENRE_DEFS['03']

    # 04: Leadership speeches, remarks & declarations
    if t in ('领导讲话', '领导人宣言', '部长声明', '主席声明'):
        return '04', GENRE_DEFS['04']
    if t == '专题文献' and _RE_SPEECH.search(title):
        return '04', GENRE_DEFS['04']

    # 01: Laws, regulations, treaties & trade agreements
    if t in ('法律法规', '协定文本', '法律教学手册'):
        return '01', GENRE_DEFS['01']
    if t == '官方文件' and ('联合国条约' in cat or '条约' in title or '公约' in title or '协定' in title or '条例' in title or '法规' in title):
        if '白皮书' not in title and '战略' not in title:
            return '01', GENRE_DEFS['01']
    if t == '专题文献' and _RE_TREATY_LAW.search(title) and '合作是否稳固' not in title and '影响' not in title and '报告' not in title:
        return '01', GENRE_DEFS['01']

    # 05 / 06: Academic papers & working papers split by Chinese vs Foreign
    if t == '工作论文':
        code = '05' if is_chinese_paper(item) else '06'
        return code, GENRE_DEFS[code]
    if t == '学术论文':
        if re.search(r'(指数报告|跨大西洋经济|annual report|index report|outlook 20\d{2})', title, re.I) and '大学' not in inst:
            return '07', GENRE_DEFS['07']
        code = '05' if is_chinese_paper(item) else '06'
        return code, GENRE_DEFS[code]
    if ('学术研究' in cat or _RE_ACADEMIC.search(inst) or _RE_ACADEMIC.search(cat)) and t in ('专题文献', '研究报告'):
        code = '05' if is_chinese_paper(item) else '06'
        return code, GENRE_DEFS[code]

    # 07: Think-tank reports, policy briefs & public commentary
    if t in ('智库报告', '智库分析', '研究报告', '政策研究', '民间社会政策声明'):
        return '07', GENRE_DEFS['07']
    if t == '专题文献' and (_RE_THINK_TANK.search(combined) or '国际研究与舆论' in cat or '评论' in title or '分析' in title):
        return '07', GENRE_DEFS['07']

    # 02: Official policy documents, white papers, strategies, guidelines
    if t in ('官方文件', '政策文件', '立场文件', '政策原则'):
        return '02', GENRE_DEFS['02']

    if t == '专题文献':
        if _RE_THINK_TANK.search(combined):
            return '07', GENRE_DEFS['07']
        if _RE_TREATY_LAW.search(title):
            return '01', GENRE_DEFS['01']
        return '02', GENRE_DEFS['02']

    if _RE_DATA.search(title):
        return '09', GENRE_DEFS['09']
    return '07', GENRE_DEFS['07']


def normalize_item(item):
    """Return a shallow copy with canonical coll/collName while preserving original topic."""
    d = dict(item)
    orig_topic = str(d.get('topic') or d.get('collName') or '').strip()
    if orig_topic and orig_topic not in GENRE_DEFS.values() and orig_topic not in ('学术论文',):
        d['topic'] = orig_topic
        tags = list(d.get('tags') or [])
        if orig_topic not in tags:
            tags.insert(0, orig_topic)
        d['tags'] = tags
    coll, coll_name = classify_genre(d)
    d['coll'] = coll
    d['collName'] = coll_name
    return d


def sort_key(item):
    """Sort by canonical genre ascending, then date descending (missing last), then title."""
    date = str(item.get('date') or '').strip()
    if re.match(r'^\d{4}$', date):
        norm_date = date + '-00-00'
    elif re.match(r'^\d{4}-\d{2}$', date):
        norm_date = date + '-00'
    elif re.match(r'^\d{4}-\d{2}-\d{2}', date):
        norm_date = date[:10]
    else:
        norm_date = ''
    return (
        str(item.get('coll') or '99'),
        0 if norm_date else 1,
        ''.join(chr(255 - ord(c)) if ord(c) < 256 else c for c in norm_date),
        str(item.get('title') or ''),
    )
