#!/usr/bin/env python3
import merge_parallel_batch as merge

BASE = merge.ROOT / '2026-12-04_长程补充'
merge.BATCH = BASE
merge.BATCH_ID = '20261204READY'
merge.SOURCES = {
    'LAW_CAUCASUS': BASE / 'round2/09_高加索与跨洲国家',
    'TT_DATABASE': BASE / 'round2/10_公开数据库镜像',
    'SPEECH_NORDIC': BASE / 'round3/04_领导讲话',
    'CNOPEN': BASE / 'round3/06_中文公开研究',
    'TT_HISTORY': BASE / 'round3/03_国际智库与学术',
    'LAW_LEGISLATION': BASE / 'round3/01_欧盟法律政策',
    'LAW_BALKAN': BASE / 'round2/08_巴尔干与东欧',
    'EUUS_HISTORY': BASE / 'round3/05_欧美关系',
    'LAW_GAPS': BASE / 'round3/02_成员国缺口',
    'SPEECH_EXTENDED': BASE / 'round3/12_领导讲话扩展',
    'LAW_LT_SK': BASE / 'round3/10_立陶宛与斯洛伐克',
    'LAW_SOUTH': BASE / 'round3/09_南欧与低地四国',
    'LAW_CENTRAL': BASE / 'round3/08_中东欧五国',
    'LAW_NORDIC': BASE / 'round3/07_北欧与西欧五国',
    'EUUS_RECOVERY': BASE / 'round3/15_欧美失败恢复',
    'CNOPEN_LATEST': BASE / 'round3/16_中文公开研究扩展',
    'TT_RECOVERY': BASE / 'round3/14_智库失败恢复',
    'LAW_COE': BASE / 'round3/13_公约与失败法律恢复',
    'LAW_MEMBER_RECOVERY': BASE / 'round3/17_成员国失败法律恢复',
    'LAW_LATEST_DEC': BASE / 'round3/18_十二月最新文献/法律',
    'TT_LATEST_DEC': BASE / 'round3/18_十二月最新文献/智库',
    'SPEECH_LATEST_DEC': BASE / 'round3/18_十二月最新文献/讲话',
    'TT_DOI_RECOVERY': BASE / 'round3/19_学术DOI恢复',
    'TT_REMAINING': BASE / 'round3/21_智库剩余恢复',
    'LAW_FINAL': BASE / 'round3/20_法律缺件收尾',
    'LAW_DEC08': merge.ROOT / '2026-12-08_一小时补充/法律',
    'TT_DEC08': merge.ROOT / '2026-12-08_一小时补充/智库',
    'SPEECH_DEC08': merge.ROOT / '2026-12-08_一小时补充/讲话',
}
merge.SOURCES = {kind: path for kind, path in merge.SOURCES.items() if (path / 'manifest.csv').exists()}
merge.main()
