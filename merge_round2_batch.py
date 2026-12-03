#!/usr/bin/env python3
import merge_parallel_batch as merge

merge.BATCH = merge.ROOT / '2026-12-04_长程补充/round2'
merge.BATCH_ID = '20261204R2'
merge.SOURCES = {
    'LAW_EU': merge.BATCH / '01_欧盟法律政策',
    'LAW_COUNTRY': merge.BATCH / '02_欧洲各国法律',
    'TT_CORE': merge.BATCH / '03_国际智库与学术',
    'SPEECH': merge.BATCH / '04_领导讲话',
    'EUUS': merge.BATCH / '05_欧美关系',
    'CNOPEN': merge.BATCH / '06_中文公开研究',
    'LAW_MICRO': merge.BATCH / '07_微型国家与冰岛',
    'LAW_BALKAN': merge.BATCH / '08_巴尔干与东欧',
    'LAW_CAUCASUS': merge.BATCH / '09_高加索与跨洲国家',
    'TT_DATABASE': merge.BATCH / '10_公开数据库镜像',
    'LAW_LATEST': merge.BATCH / '11_最新医药法律',
    'SPEECH_LATEST': merge.BATCH / '12_最新讲话',
}
merge.SOURCES = {kind: path for kind, path in merge.SOURCES.items() if (path / 'manifest.csv').exists()}
merge.main()
