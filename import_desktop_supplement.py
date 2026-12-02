#!/usr/bin/env python3
import csv
import hashlib
import os
import re
import shutil
import unicodedata
from pathlib import Path

SOURCE = Path('/Users/angel/Desktop/中欧经贸关系_文献总库_2026-11-30')
ROOT = Path('/Users/angel/Desktop/中欧长程资料')

CNKI = [37, 38, 39, 40, 41, 42, 44, 79, 80, 81, 153, 196, 197, 198, 199, 200, 201, 202, 203, 204, 205, 207, 208, 209, 210, 211, 212, 213, 214, 215, 217, 218, 219, 220, 222, 223, 224, 225, 227, 228, 229, 286, 288, 289, 290, 291, 292, 293, 294, 295, 296, 297, 298, 300, 301, 302, 311, 315, 318, 320, 321, 322, 323, 362, 363, 364, 365, 366, 367, 368, 369, 370, 371, 372, 373, 375, 376, 377, 378, 379, 380, 381, 382, 383, 384, 385]
CNOPEN = [3, 7, 14, 17, 19, 47, 48, 51, 53, 118, 120, 121, 125, 156, 158, 159, 160, 164, 166, 167, 168, 169, 170, 235, 242, 243, 245, 247, 248, 304, 325, 389, 391, 392, 396]
TT = {
    21: '一带一路倡议：国内利益、官僚政治与欧中关系',
    22: '后疫情时代的中国—保加利亚经济关系',
    27: '欧中经济关系与全球经济失衡',
    28: '跨越贸易分歧：中国如何看待欧洲在贸易冲突中的角色',
    29: '在第三方市场与中国竞争',
    30: '国际权力：贸易网络、市场支配与地缘政治',
    62: '2008年金融危机后欧盟与中国双边贸易的发展：聚类分析',
    64: '中国进口、欧盟反倾销措施与企业绩效',
    77: '欧中双边贸易失衡：结构与趋势',
    78: '数字汽车产品的全球价值链：欧洲中国汽车导航系统整合研究',
    138: '贸易诱发技术变迁：中国进口对创新、信息技术与生产率的影响',
    144: '德国工业如何应对第二次中国冲击',
    145: '“中国冲击2.0”与欧洲工业未来：欧盟和英国如何应对中国技术优势',
    147: '“中国冲击2.0”：结构性驱动因素及其对欧元区的影响',
    148: '“中国冲击2.0”：德国自满的代价',
    149: '比较优势趋同：欧盟面临的第二次中国冲击',
    151: '中国出口扩张的两面性：总体出口增长与“中国冲击2.0”的统一检验',
    152: '全球进口支出加速：“中国冲击2.0”叙事忽略了什么',
    174: '中国银行向欧盟扩张的地缘经济学',
    175: '欧盟贸易防御工具中的商业与安全',
    177: '欧洲经济安全战略',
    179: '欧中关系：去风险还是脱钩——欧盟对华战略的未来',
    180: '框架与议题联动：地缘经济转向中的欧盟贸易政策',
    182: '欧盟与中国在去风险与合作之间：2035年情景分析',
    184: '不再中立：欧洲央行与欧元国际角色的地缘政治化',
    185: '欧盟对华去风险战略的次国家维度',
    186: '作为经济安全工具的欧盟贸易政策',
    187: '胡萝卜与大棒：欧盟能否在地缘经济秩序中平衡贸易与安全',
    189: '欧洲对华经济政策：再平衡相互依赖的定向战略',
    190: '从叙事到规则：2022—2024年欧盟对华去风险的制度化',
    191: '地缘政治化的监管再校准：欧盟可持续贸易监管回撤的解释',
    192: '中国的去风险为何比欧洲更有效',
    193: '强化欧盟经济安全：从危机应对转向主动预判',
    194: '反经济胁迫工具：变化地缘政治格局下欧盟广义贸易防御工具分析',
    195: '贸易战与能源转型之间：欧中贸易冲突对德国可再生能源企业的影响',
    268: '欧洲吸引中国电动汽车投资的明智战略',
    269: '欧盟对中国新能源汽车反补贴调查的合法性及规范影响分析',
    271: '欧盟对华新能源汽车反补贴调查：法律框架、程序与结果分析',
    273: '“购买欧洲货”规则如何帮助拯救欧洲汽车产业',
    274: '欧盟碳边境调节机制对中国机电产业贸易的影响',
    275: '碳边境调节机制的量化评估：对中欧贸易及中国省级脆弱性的影响',
    276: '战略全球供应链、中国与欧盟关键原材料的作用',
    277: '欧盟对华电动汽车反补贴税：争议与前景',
    278: '欧盟碳边境调节机制对中国汽车产品出口贸易的影响',
    279: '韧性供应链下的亚欧集装箱航线与中欧班列协同策略',
    280: '数字赋能、地缘适应与绿色转型：全球供应链韧性下中欧班列高质量发展新路径',
    281: '从矿石到精炼厂：巴基斯坦关键矿产与欧盟减少对华依赖战略',
    282: '地缘冲击与欧亚供应链韧性：基于中欧班列网络的事件研究',
    283: '中白工业园中欧班列供应链流程建模的经济效益：物流效率定量评估',
    285: '从贸易战到合作：中国应对欧盟碳边境调节机制的策略',
    309: '欧盟是地缘经济行为体吗？近期欧洲贸易与投资政策述评',
    310: '欧盟贸易与投资政策的地缘经济转向：对发展中国家的影响',
    338: '欧洲金融安全与中国经济治国方略：以一带一路倡议为例',
    340: '欧中战略展望',
    346: '贸易政策审议：开放、可持续与进取型贸易政策',
    348: '欧洲竞争力的未来：A卷——战略框架',
    349: '欧洲竞争力的未来：B卷——深入分析与政策建议',
    351: '欧洲追求全球经济影响力：生产率悖论与德拉吉报告',
    352: '应对碎片化的全球贸易体系：中央银行的视角',
    356: '塞尔维亚与中国双边贸易的比较优势与贸易平衡评估',
    360: '德拉吉欧洲竞争力报告：参与、协作和经济地理的挑战',
    361: '构建新型欧中功能性关系的必要性',
}

THEMES = {
    '01_总体框架与中欧关系': '政治外交', '02_贸易差额与增加值': '经济贸易',
    '03_收益分配与劳动调整': '经济贸易', '04_产业创新与数字技术': '科技能源',
    '05_欧盟战略_经济安全与规则': '安全法律', '06_供应链_关键矿产与绿色转型': '科技能源',
    '07_投资_本地化与国别案例': '经济贸易', '08_全球治理与官方政策': '政治外交',
    '09_企业环境与行业报告': '经济贸易',
}

def norm(value):
    value = unicodedata.normalize('NFKC', value or '').lower()
    return re.sub(r'[^a-z0-9一-鿿]', '', value)


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def link(source, target):
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if target.stat().st_size != source.stat().st_size:
            raise ValueError('目标文件已存在但大小不同：' + str(target))
        return
    try:
        os.link(source, target)
    except OSError:
        shutil.copy2(source, target)


def existing_titles(root):
    titles = set()
    manifest = root / 'manifest.csv'
    if not manifest.exists():
        return titles
    for row in csv.DictReader(manifest.open(encoding='utf-8-sig', newline='')):
        for key in ['标题', '中文题名', '原文标题']:
            if row.get(key):
                titles.add(norm(row[key]))
    return titles


def write_manifest(root, rows):
    fields = list(rows[0])
    with (root / 'manifest.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def chinese_record(row, target, public):
    return {
        '分类': THEMES[row['主题']], '标题': row['题名'], '作者': row['作者'].replace(';', '；'),
        '机构': row['来源'], '年份': row['年份'], '来源': row['来源'],
        '关键词': row['主题'].replace('_', '、') + ('；公开中文研究' if public else '；知网'),
        '检索词': '桌面中欧经贸关系总库补充', '知网详情URL': row['原始链接'],
        '本地文件名': target.as_posix(), '文件类型': 'PDF', '页数': row['页数'],
        '文件大小字节': str((SOURCE / row['本地路径']).stat().st_size), '下载状态': '已下载',
        '校验与备注': 'PDF文件头及SHA256与桌面总目录一致；' + row['全文提取状态'],
    }


def main():
    catalog = {int(r['总序号']): r for r in csv.DictReader((SOURCE / '99_检索与交付/总目录.csv').open(encoding='utf-8-sig', newline=''))}
    counts = {'知网文献': 0, '中文公开研究': 0, '国际智库研究': 0}
    for collection, ids in [('知网文献', CNKI), ('中文公开研究', CNOPEN), ('国际智库研究', sorted(TT))]:
        root = ROOT / collection
        root.mkdir(parents=True, exist_ok=True)
        manifest = root / 'manifest.csv'
        rows = list(csv.DictReader(manifest.open(encoding='utf-8-sig', newline=''))) if manifest.exists() else []
        titles = existing_titles(root)
        for item_id in ids:
            row = catalog[item_id]
            source = SOURCE / row['本地路径']
            if row['文献形态'] != 'PDF' or not source.is_file():
                raise ValueError(f'{item_id} 不是可入库PDF：{source}')
            with source.open('rb') as f:
                if not f.read(8).startswith(b'%PDF-'):
                    raise ValueError(f'{item_id} PDF文件头无效：{source}')
            actual_sha = sha256(source)
            if actual_sha != row['SHA256']:
                raise ValueError(f'{item_id} SHA256与总目录不一致：{source}')
            if norm(row['题名']) in titles:
                print('跳过同题', collection, item_id, row['题名'])
                continue
            if collection == '国际智库研究':
                relative = Path('08_桌面中欧经贸补充') / row['主题'] / source.name
                target = root / relative
                link(source, target)
                category = re.sub(r'^\d+_', '', row['主题']).replace('_', '、')
                record = {
                    '标题': row['题名'], '中文题名': TT[item_id], '机构': row['来源'],
                    '国家/地区': '国际组织' if any(x in row['来源'] for x in ['European', 'World Bank', 'ECB']) else '国际研究',
                    '日期': row['年份'], '主题': category, '作者': row['作者'].replace(';', '；'),
                    '落地页': row['原始链接'], 'PDF URL': row['原始链接'] if row['原始链接'].lower().endswith('.pdf') else '',
                    '本地文件': relative.as_posix(), '状态': '已下载并验证', '页数': row['页数'],
                    '文件大小（字节）': str(source.stat().st_size),
                    '核验说明': f'PDF文件头有效；SHA256={actual_sha}；{row["全文提取状态"]}；DOI={row["DOI"]}',
                }
            else:
                relative = Path(row['本地路径'])
                target = root / relative
                link(source, target)
                record = chinese_record(row, relative, collection == '中文公开研究')
            rows.append(record)
            titles.add(norm(row['题名']))
            counts[collection] += 1
        if rows:
            write_manifest(root, rows)
    print('实际新增', counts, '合计', sum(counts.values()))

if __name__ == '__main__':
    main()
