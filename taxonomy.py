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
    r'欧盟理事会.*结论|欧洲理事会.*结论|中欧峰会|英欧峰会|eu-uk summit|leaders meeting press release|'
    r'首届联合声明|ministerial statement|roundtable summary|'
    r'领导人会晤中方通报|气候变化联合声明|气候变化的联合声明|'
    r'贸易投资磋商联合声明|joint eu-china press statement)',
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
    r'博士|硕士|学位论文|学报|法学|经济研究|国际问题研究|欧洲研究|世界经济|外交评论|'
    r'nber|annualreview|bpea|北大期刊|马克思主义研究)',
    re.I,
)
_RE_SPEECH = re.compile(
    r'(讲话|致辞|演讲|发言|开幕声明|keynote|speech|remarks|address|statement after summit)',
    re.I,
)
_RE_THINK_TANK = re.compile(
    r'(bruegel|merics|ecfr|ceps|epc|csis|stimson|carnegie|chatham|\bespi\b|brookings|\brand\b|'
    r'istituto affari internazionali|\biai\b|euiss|european union institute for security studies|'
    r'\beprs\b|european parliamentary research service|\bcer\b|centre for european reform|'
    r'\bswp\b|stiftung wissenschaft und politik|\bcrs\b|congressional research service|'
    r'europeum|businesseurope|\betuc\b|medicines for europe|senedd\s*research|\biied\b|'
    r'stanford university|greens\s*efa|draghi[- ]report|可视化报告|政治全景汇编|'
    r'kielinstitute|rhodium|etnc|uscc|banca\s*d\'?italia|bertelsmann|eupinions|慕安会报告|munich security report|'
    r'policy brief|briefing|commentary|analysis|outlook|yearbook|review|audit|report)',
    re.I,
)
_RE_OFFICIAL_POLICY = re.compile(
    r'(白皮书|国家安全战略|eu-china战略展望|战略展望|商务部回应|对欧盟政策文件|'
    r'中欧合作2020战略规划)',
    re.I,
)
_RE_THINK_TANK_INST = re.compile(
    r'(bruegel|merics|ecfr|ceps|epc|csis|stimson|carnegie|chatham|\bespi\b|brookings|\brand\b|'
    r'istituto affari internazionali|\biai\b|euiss|european union institute for security studies|'
    r'\beprs\b|european parliamentary research service|\bcer\b|centre for european reform|'
    r'\bswp\b|stiftung wissenschaft und politik|\bcrs\b|congressional research service|'
    r'europeum|businesseurope|\betuc\b|medicines for europe|senedd\s*research|\biied\b|'
    r'stanford university|greens\s*efa|kielinstitute|rhodium|etnc|uscc|banca\s*d\'?italia|bertelsmann|eupinions)',
    re.I,
)
_RE_RESEARCH_TITLE = re.compile(
    r'(policy brief|briefing|commentary|analysis|outlook|yearbook|review|audit|report|'
    r'可视化报告|政治全景汇编|慕安会报告|munich security report)',
    re.I,
)
_RE_OFFICIAL_INST = re.compile(
    r'(european central bank|european commission|european council|european parliament|'
    r'欧盟委员会|欧委会|欧洲央行|欧盟理事会|欧洲理事会|国务院|外交部|商务部)',
    re.I,
)
_RE_FOREIGN_PAPER_MARKER = re.compile(
    r'(huntington_1993|autordornhanson|nyman_2014|rogelja-tsimonis|vreckoilc|'
    r'nber-w\d+|annualreview|bpea_mit)',
    re.I,
)
_RE_HANDBOOK = re.compile(r'(培训手册|trainer[’\']?s manual|handbook|新闻稿)', re.I)
_RE_DECISION = re.compile(r'(批准决定|理事会决定|实施决定|signed decision|缔结决定|签署决定)', re.I)
_RE_DATA = re.compile(r'(数据集|dataset|statistics|清单索引|索引表|文献清单|index\b)', re.I)
_RE_CELEX_DATE = re.compile(r'2(19\d{2}|20\d{2})A(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])')
_RE_CELEX_YEAR = re.compile(r'[23](19\d{2}|20\d{2})[ADRL]')
_RE_YEAR = re.compile(r'(?<!\d)(19[5-9]\d|20[0-2]\d)(?!\d)')
_RE_CN_AUTHOR_TITLE = re.compile(r'_(?!英文$|中文$|全文$|修订$|原版$|译文$|摘要$|附录$)[一-龥]{2,4}$')


def infer_date(item):
    """Return explicit date, or derive CELEX/filename date for undated treaties/agreements."""
    raw = str(item.get('date') or '').strip()
    if raw:
        return raw
    s = f"{item.get('title') or ''} {str(item.get('file') or '').split('/')[-1]}"
    m = _RE_CELEX_DATE.search(s)
    if m:
        return f'{m.group(1)}-{m.group(2)}-{m.group(3)}'
    m = _RE_CELEX_YEAR.search(s)
    if m:
        return m.group(1)
    if item.get('type') in ('协定文本', '官方文件') and item.get('coll') in ('01', '02', '03'):
        m = _RE_YEAR.search(s)
        if m:
            return m.group(1)
    return ''


def is_chinese_paper(item):
    """Distinguish Chinese-language academic papers (05) from foreign-language (06)."""
    item_id = str(item.get('id') or '').upper()
    lang = str(item.get('lang') or '').lower()
    if item_id.startswith('CNOPEN-') or item_id.startswith('CNKI-'):
        return True
    if lang.startswith('zh') or 'cn' in lang:
        return True
    if lang.startswith(('en', 'fr', 'de', 'es', 'it', 'pt', 'nl', 'pl', 'ru')):
        return False
    orig = str(item.get('originalTitle') or '').strip()
    title = str(item.get('title') or '').strip()
    fname = str(item.get('file') or '').split('/')[-1]
    inst = str(item.get('inst') or '').strip()
    authors = str(item.get('authors') or '').strip()
    tags_s = ' '.join(str(x) for x in (item.get('tags') or []))
    cat = str(item.get('cat') or '')
    if 'cnki' in fname.lower() or '知网' in (inst + tags_s + cat):
        return True
    if _RE_CJK.search(authors) and _RE_CJK.search(title):
        return True
    if _RE_CN_AUTHOR_TITLE.search(title) or '《' in inst and _RE_CJK.search(inst):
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
    item_id = str(item.get('id') or '').upper()
    if item_id.startswith('EP_PV_'):
        return '03', GENRE_DEFS['03']
    if item_id.startswith('EC_IP_'):
        return '02', GENRE_DEFS['02']
    if re.search(r'\bSR[-_](?:19|20)\d{2}[-_]\d{2}', item_id + str(item.get('file') or ''), re.I) or str(item.get('cat') or '').startswith('欧洲审计院特别报告'):
        return '02', GENRE_DEFS['02']
    t = str(item.get('type') or '').strip()
    cat = str(item.get('cat') or '').strip()
    title = str(item.get('title') or '').strip()
    orig = str(item.get('originalTitle') or '').strip()
    inst = str(item.get('inst') or '').strip()
    fmt = str(item.get('fmt') or '').strip().lower()
    combined = f'{title} {orig} {cat} {inst}'

    # 09: Public datasets & indexes
    if t in ('公开数据集', '清单索引') or fmt in ('csv', 'json', 'xlsx', 'zip') or title == '文献清单':
        return '09', GENRE_DEFS['09']

    # 08: ERA / case-law practical legal training materials & manuals
    if t in ('法律研究资料', '法律教学手册', '法律案例', '司法判决'):
        return '08', GENRE_DEFS['08']
    if t == '专题文献' and '法院' in title and '新闻稿' in title:
        return '08', GENRE_DEFS['08']

    # 03: Meeting communiqués, council conclusions, summit joint statements
    if t in ('智库公报', '会议纪要', '会议记录', '峰会公报'):
        return '03', GENRE_DEFS['03']
    if t == '领导讲话' and re.search(r'联合声明|joint statement|峰会公报|会议公报|communiqu', f'{title} {orig}', re.I):
        return '03', GENRE_DEFS['03']
    if t in ('官方文件', '政策文件', '专题文献', '部长声明', '主席声明') and _RE_MEETING.search(f'{title} {orig}'):
        if '官方公报' not in title and '条例' not in title and '法案' not in title and '网络安全法' not in title:
            return '03', GENRE_DEFS['03']

    # 04: Leadership speeches, remarks & declarations
    if t in ('领导讲话', '领导人宣言', '部长声明', '主席声明'):
        return '04', GENRE_DEFS['04']
    if t == '专题文献' and _RE_SPEECH.search(title):
        return '04', GENRE_DEFS['04']

    # Reclassify LIB '研究报告' mislabeled official strategies / academic papers
    if t == '研究报告':
        if _RE_OFFICIAL_POLICY.search(title) and not _RE_CN_AUTHOR_TITLE.search(title) and '评析' not in title:
            return '02', GENRE_DEFS['02']
        if _RE_FOREIGN_PAPER_MARKER.search(combined):
            return '06', GENRE_DEFS['06']
        if (_RE_CN_AUTHOR_TITLE.search(title) or '北大期刊' in title or '马克思主义研究' in title
                or 'SWU_' in title or '上外中欧研究中心' in title):
            return '05', GENRE_DEFS['05']
        if 'SCNU_' in title:
            return '05', GENRE_DEFS['05']
        return '07', GENRE_DEFS['07']

    # Non-official think-tank / parliamentary research service / advocacy docs
    if (t in ('官方文件', '立场文件', '专题文献')
            and (_RE_THINK_TANK_INST.search(f'{inst} {title}')
                 or (_RE_RESEARCH_TITLE.search(title) and not _RE_OFFICIAL_INST.search(inst)))
            and not _RE_OFFICIAL_POLICY.search(title)
            and not re.search(r'欧洲审计院|European Court of Auditors', inst, re.I)):
        if not ('欧盟委员会' in inst and '战略展望' in title) and '条例' not in title and '法案' not in title:
            if not ('欧洲议会' in inst and '决议' in title and 'EPRS' not in inst and 'Research Service' not in inst):
                return '07', GENRE_DEFS['07']

    # 01: Laws, regulations, treaties & trade agreements
    if t == '法律法规':
        if re.search(r'临时议程|会议通知|会议结论|理事会.*结论|欧洲理事会.*结论', title, re.I):
            return '03', GENRE_DEFS['03']
        if re.search(r'影响评估|评估表|执行摘要|年度报告|年报|行动计划|实施方案|工作文件|封面函|情况说明|审查报告|实施与执行审查|正式报告|统计与趋势|报告\(|报告$|意见\b|EESC意见', title, re.I):
            return '02', GENRE_DEFS['02']
    if t in ('法律法规', '协定文本', '官方文件') and re.search(r'^\s*(?:press release|新闻稿)|原则性达成|agreement in principle', f'{title} {orig}', re.I):
        return '02', GENRE_DEFS['02']
    if t in ('法律法规', '协定文本'):
        return '01', GENRE_DEFS['01']
    if t == '官方文件' and (
        '联合国条约' in cat or '条约' in title or '公约' in title or '协定' in title
        or '条例' in title or '法规' in title or _RE_DECISION.search(title)
    ):
        if all(word not in title for word in ('白皮书', '战略', '评析', '行动计划', '意见')):
            return '01', GENRE_DEFS['01']
    if t == '专题文献' and _RE_TREATY_LAW.search(title) and not any(
        w in title for w in ('合作是否稳固', '影响', '报告', '规则：', '分析')
    ):
        return '01', GENRE_DEFS['01']

    # 05 / 06: Academic papers & working papers split by Chinese vs Foreign
    if t == '工作论文':
        code = '05' if is_chinese_paper(item) else '06'
        return code, GENRE_DEFS[code]
    if t == '学术论文':
        if 'senedd' in inst.lower():
            return '07', GENRE_DEFS['07']
        if re.search(r'(指数报告|跨大西洋经济|annual report|index report|outlook 20\d{2})', title, re.I) and '大学' not in inst:
            return '07', GENRE_DEFS['07']
        code = '05' if is_chinese_paper(item) else '06'
        return code, GENRE_DEFS[code]
    if ('学术研究' in cat or _RE_ACADEMIC.search(inst) or _RE_ACADEMIC.search(cat)) and t == '专题文献':
        code = '05' if is_chinese_paper(item) else '06'
        return code, GENRE_DEFS[code]

    # 07: Think-tank reports, policy briefs & public commentary
    if t in ('智库报告', '智库分析', '政策研究', '民间社会政策声明'):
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


_COUNTRY_RULES = [
    ('中国', ('中国', '中华人民共和国', '国务院', '商务部', '外交部')),
    ('欧盟', ('欧盟', '欧洲联盟', 'european union', 'european commission', 'european council', 'european parliament', '欧盟委员会')),
    ('德国', ('德国', 'germany', 'german', 'deutschland')),
    ('法国', ('法国', 'france', 'french', 'elysee')),
    ('英国', ('英国', 'united kingdom', 'britain', 'gov.uk')),
    ('西班牙', ('西班牙', 'spain', 'spanish')),
    ('意大利', ('意大利', 'italy', 'italian')),
    ('波兰', ('波兰', 'poland', 'polish')),
    ('荷兰', ('荷兰', 'netherlands', 'dutch')),
    ('比利时', ('比利时', 'belgium', 'belgian')),
    ('瑞典', ('瑞典', 'sweden', 'swedish')),
    ('挪威', ('挪威', 'norway', 'norwegian')),
    ('丹麦', ('丹麦', 'denmark', 'danish')),
    ('芬兰', ('芬兰', 'finland', 'finnish')),
    ('奥地利', ('奥地利', 'austria', 'austrian')),
    ('瑞士', ('瑞士', 'switzerland', 'swiss')),
    ('爱尔兰', ('爱尔兰', 'ireland', 'irish')),
    ('葡萄牙', ('葡萄牙', 'portugal', 'portuguese')),
    ('希腊', ('希腊', 'greece', 'greek')),
    ('捷克', ('捷克', 'czech', 'czechia')),
    ('斯洛伐克', ('斯洛伐克', 'slovakia', 'slovak')),
    ('匈牙利', ('匈牙利', 'hungary', 'hungarian')),
    ('罗马尼亚', ('罗马尼亚', 'romania', 'romanian')),
    ('保加利亚', ('保加利亚', 'bulgaria', 'bulgarian')),
    ('克罗地亚', ('克罗地亚', 'croatia', 'croatian')),
    ('斯洛文尼亚', ('斯洛文尼亚', 'slovenia', 'slovenian')),
    ('爱沙尼亚', ('爱沙尼亚', 'estonia', 'estonian')),
    ('拉脱维亚', ('拉脱维亚', 'latvia', 'latvian')),
    ('立陶宛', ('立陶宛', 'lithuania', 'lithuanian')),
    ('卢森堡', ('卢森堡', 'luxembourg')),
    ('马耳他', ('马耳他', 'malta', 'maltese')),
    ('塞浦路斯', ('塞浦路斯', 'cyprus', 'cypriot')),
    ('冰岛', ('冰岛', 'iceland', 'icelandic')),
    ('乌克兰', ('乌克兰', 'ukraine', 'ukrainian')),
]
_EU_MEMBER_JURISDICTIONS = {'德国','法国','西班牙','意大利','波兰','荷兰','比利时','瑞典','丹麦','芬兰','奥地利','爱尔兰','葡萄牙','希腊','捷克','斯洛伐克','匈牙利','罗马尼亚','保加利亚','克罗地亚','斯洛文尼亚','爱沙尼亚','拉脱维亚','立陶宛','卢森堡','马耳他','塞浦路斯'}
_CHINA_MARKERS = re.compile(r'中国|中欧|对华|涉华|china|chinese|sino|beijing|hong kong|香港|taiwan|台湾', re.I)


def classify_scope(item):
    title = str(item.get('title') or item.get('nameZh') or item.get('name') or item.get('originalTitle') or '')
    inst = str(item.get('inst') or '')
    cat = str(item.get('cat') or item.get('topic') or '')
    src = str(item.get('src') or item.get('url') or '')
    tags_s = ' '.join(str(x) for x in (item.get('tags') or item.get('themes') or []))
    combined = f'{title} {inst} {cat} {src} {tags_s}'.lower()
    coll = str(item.get('coll') or item.get('archiveCollection') or '')
    kind = str(item.get('type') or item.get('archiveType') or '')
    official_eu = re.compile(
        r'European Commission|European Council(?! on Foreign Relations)|Council of the European Union|'
        r'European Parliament|European Central Bank|European Court of Auditors|'
        r'European Union Institute for Security Studies|European External Action Service|'
        r'欧盟委员会|欧委会|欧洲理事会|欧盟理事会|欧洲议会|欧洲央行|欧洲审计院|欧盟对外行动署',
        re.I,
    )
    jurisdiction = ''
    if official_eu.search(inst) or (not inst and official_eu.search(title)):
        jurisdiction = '欧盟'
    elif not inst and re.search(r'(eur-lex\.europa\.eu|consilium\.europa\.eu|ec\.europa\.eu|ecb\.europa\.eu|europarl\.europa\.eu)', src, re.I):
        jurisdiction = '欧盟'
    if not jurisdiction and str(item.get('country') or '') in {country for country, _ in _COUNTRY_RULES}:
        jurisdiction = str(item['country'])
    if not jurisdiction and coll == '01' and str(item.get('id') or '').startswith(('LAW-', 'LAW_')):
        existing = str(item.get('jurisdiction') or '')
        if existing in {country for country, _ in _COUNTRY_RULES} | {'欧盟', '国际与多边机制'}:
            jurisdiction = existing
    if not jurisdiction:
        for country, markers in _COUNTRY_RULES[1:]:
            if any(marker.lower() in inst.lower() for marker in markers):
                jurisdiction = country
                break
    if not jurisdiction and (coll == '05' or (item.get('side') == 'CN' and coll in ('01', '02', '03', '04'))):
        jurisdiction = '中国'
    if not jurisdiction and coll == '01':
        for country, markers in _COUNTRY_RULES:
            if any(marker.lower() in title.lower() for marker in markers):
                jurisdiction = country
                break
    if not jurisdiction:
        jurisdiction = '国际与多边机制'
    non_eu_europe = {'英国', '挪威', '瑞士', '冰岛', '乌克兰', '阿尔巴尼亚', '安道尔', '亚美尼亚', '阿塞拜疆', '白俄罗斯', '波斯尼亚和黑塞哥维那', '格鲁吉亚', '哈萨克斯坦', '科索沃', '列支敦士登', '摩尔多瓦', '摩纳哥', '黑山', '北马其顿', '俄罗斯', '圣马力诺', '塞尔维亚', '土耳其', '梵蒂冈'}
    if jurisdiction == '中国':
        region = '中国'
    elif jurisdiction == '欧盟':
        region = '欧盟机构'
    elif jurisdiction in _EU_MEMBER_JURISDICTIONS:
        region = '欧盟成员国'
    elif jurisdiction in non_eu_europe:
        region = '非欧盟欧洲'
    else:
        region = '国际与多边机制'
    text = f'{title} {kind}'.lower()
    if coll == '01':
        if re.search(r'提案|草案|征求意见|proposal|draft|consultation', text, re.I):
            legal_type = '立法提案与征求意见'
        elif re.search(r'判决|案例|法院|judg(e)?ment|case law|curia', text, re.I):
            legal_type = '司法案例与实务'
        elif re.search(r'协定|条约|公约|agreement|treaty|convention|protocol', text, re.I):
            legal_type = '条约与协定'
        elif re.search(r'决定|实施法令|decision|implementing regulation|implementing directive', text, re.I):
            legal_type = '决定与实施法令'
        elif re.search(r'建议|指南|recommendation|guideline|guidance', text, re.I):
            legal_type = '建议与指南'
        else:
            legal_type = '法律与条例'
    elif coll == '02':
        if re.search(r'提案|草案|征求意见|proposal|draft|consultation', text, re.I):
            legal_type = '立法提案与征求意见'
        elif re.search(r'建议|指南|recommendation|guideline|guidance', text, re.I):
            legal_type = '建议与指南'
        else:
            legal_type = '官方政策与行政文件'
    elif coll == '03':
        legal_type = '会议公报与纪要'
    elif coll == '04':
        legal_type = '领导讲话与声明'
    elif coll == '08':
        legal_type = '司法案例与实务'
    else:
        legal_type = '其他文件'
    china_related = bool(item.get('side') == 'CN' or _CHINA_MARKERS.search(combined))
    return {'region': region, 'jurisdiction': jurisdiction, 'legalType': legal_type, 'chinaRelated': china_related}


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
    if d.get('side') == 'INTL' and ('国新办' in str(d.get('inst') or '') + str(d.get('title') or '') or '中方官方' in str(d.get('inst') or '')):
        d['side'] = 'CN'
    coll, coll_name = classify_genre(d)
    if d.get('type') == '法律法规' and coll == '02':
        d['type'] = '官方文件'
    elif d.get('type') == '法律法规' and coll == '03':
        d['type'] = '会议记录'
    d['coll'] = coll
    d['collName'] = coll_name
    d.update(classify_scope(d))
    return d


GENRE_EVIDENCE_ORDER = {
    '01': 0, '02': 1, '03': 2, '04': 3, '07': 4,
    '05': 5, '06': 6, '08': 7, '09': 8,
}


def sort_key(item):
    """Sort by topic, evidence level, date descending (missing last), then title."""
    date = str(item.get('date') or '').strip()
    if re.match(r'^\d{4}$', date):
        norm_date = date + '-00-00'
    elif re.match(r'^\d{4}-\d{2}$', date):
        norm_date = date + '-00'
    elif re.match(r'^\d{4}-\d{2}-\d{2}', date):
        norm_date = date[:10]
    else:
        norm_date = ''
    topic = str(item.get('cat') or item.get('topic') or item.get('collName') or '其他').strip().casefold()
    return (
        topic,
        GENRE_EVIDENCE_ORDER.get(str(item.get('coll') or ''), 99),
        0 if norm_date else 1,
        ''.join(chr(255 - ord(c)) if ord(c) < 256 else c for c in norm_date),
        str(item.get('title') or ''),
    )
