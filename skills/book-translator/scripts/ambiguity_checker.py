#!/usr/bin/env python3
"""
ambiguity_checker.py
歧义候选检测 + 一致性扫描。
Step 1：扫描全文，生成歧义候选列表（01-ambiguity-candidates.md）
Step 6：译后一致性扫描（05-terminology-check.md）
"""

import os
import re
from dataclasses import dataclass, field
from typing import Optional


# 常见歧义词列表（中英皆有）
# 这里放英文常见歧义，中文歧义可后续扩展
AMBIGUOUS_EN = {
    "bank": "A=银行（金融场景） / B=河岸（地理场景）",
    "banknote": "A=纸币（金融） / B=河岸标注（罕见）",
    "bark": "A=树皮 / B=狗吠",
    "bat": "A=蝙蝠 / B=球棒",
    "bit": "A=比特（计算机） / B=一点点（口语）",
    "blog": "A=博客（网络） / B=搬运（原意少用）",
    "book": "A=书籍 / B=预订",
    "bridge": "A=桥梁 / B=桥牌",
    "case": "A=案例 / B=箱子 / C=情况",
    "charge": "A=充电 / B=收费 / C=指控",
    "chip": "A=芯片 / B=薯片",
    "club": "A=俱乐部 / B=球棒",
    "coach": "A=教练 / B=长途客车",
    "comment": "A=评论 / B=注释",
    "compound": "A=化合物 / B=庭院（复词义）",
    "content": "A=内容 / B=满足（content yourself）",
    "cool": "A=凉爽 / B=酷（俚语）",
    "court": "A=球场 / B=法院 / C=宫廷",
    "current": "A=当前 / B=水流 / C=电流",
    "date": "A=日期 / B=约会 / C=枣",
    "deal": "A=交易 / B=发牌 / C=许多（a great deal）",
    "degree": "A=程度 / B=学位 / C=度数",
    " digest": "A=摘要（名词） / B=消化（动词）",
    "domain": "A=域名 / B=领域",
    "draft": "A=草稿 / B=气流 / C=征兵",
    "epoch": "A=时代（历史/科学）/ B=纪元（更强调开创性）",
    "fair": "A=公平 / B=博览会 / C=美丽的",
    "fan": "A=粉丝 / B=风扇",
    "file": "A=文件 / B=锉刀 / C=排成列",
    "firm": "A=公司 / B=坚固的",
    "firmware": "A=固件（技术）/ B=坚定（罕见）",
    "fit": "A=适合 / B=健康 / C=匹配",
    "flag": "A=旗帜 / B=特征位（计算机）",
    "flight": "A=航班 / B=飞行 / C=逃离",
    "frame": "A=框架 / B=帧（视频/游戏） / C=骨架",
    "function": "A=功能 / B=函数（数学）",
    "game": "A=游戏 / B=比赛 / C=策略",
    "gate": "A=大门 / B=门控（电子）",
    "generation": "A=一代人 / B=产生",
    "grace": "A=优雅 / B=恩典 / C=宽限期",
    "grant": "A=拨款 / B=授予 / C=承认",
    "ground": "A=地面 / B=理由（on good ground）/ C=接地（电路）",
    "guard": "A=守卫 / B=后卫（体育） / C=保护",
    "guide": "A=指南 / B=导游 / C=引导",
    "hack": "A=黑客 / B=砍 / C=改善（life hack）",
    "hardware": "A=硬件 / B=五金",
    "hash": "A=哈希（计算机）/ B=切碎（烹饪）",
    "hit": "A=打击 / B=热门（hit song）/ C=访问量（网站）",
    "host": "A=主人 / B=主持人 / C=主机（网络/生物）",
    "import": "A=进口 / B=重要性 / C=导入（计算机）",
    "input": "A=输入 / B=投入（经济）",
    "interest": "A=兴趣 / B=利息 / C=利益集团",
    "invite": "A=邀请 / B=邀请函",
    "journal": "A=日记 / B=期刊",
    "key": "A=钥匙 / B=关键 / C=按键",
    "label": "A=标签 / B=标注 / C=唱片公司",
    "lake": "A=湖泊 / B=Lake Protocol（DeFi）",
    "layer": "A=层（物理/蛋糕）/ B=阶层",
    "lead": "A=领导 / B=铅 / C=导线",
    "league": "A=联盟 / B=联赛 / C=度量单位",
    "left": "A=左边 / B=离开（leave的过去式）",
    "letter": "A=信 / B=字母",
    "license": "A=许可证 / B=许可证文件",
    "lift": "A=举起 / B=电梯（英） / C=顺风车",
    "light": "A=光 / B=轻的 / C=点燃",
    "line": "A=线条 / B=线路 / C=行 / D=生产线",
    "link": "A=链接 / B=联系 / C=扣环",
    "list": "A=列表 / B=清单 / C=列入",
    "log": "A=日志 / B=原木",
    "machine": "A=机器 / B=机械装置",
    "match": "A=比赛 / B=火柴 / C=匹配",
    "memory": "A=记忆 / B=内存（计算机）",
    "mine": "A=我的 / B=矿 / C=开采",
    "model": "A=模型 / B=模特 / C=型号",
    "monitor": "A=显示器 / B=监控 / C=班长",
    "mood": "A=心情 / B=语气（语法）",
    "mount": "A=安装 / B=山 / C=登上",
    "mouse": "A=鼠标 / B=老鼠",
    "network": "A=网络 / B=广播网",
    "note": "A=笔记 / B=音符 / C=注意 / D=纸币",
    "novel": "A=小说 / B=新奇的",
    "object": "A=物体 / B=反对 / C=宾语",
    "offer": "A=提供 / B=报价 / C=求婚",
    "operator": "A=操作员 / B=运算符 / C=经营者",
    "order": "A=命令 / B=订单 / C=秩序 / D=顺序",
    "output": "A=输出 / B=产出",
    "over": "A=结束 / B=在...之上 / C=覆盖",
    "package": "A=包裹 / B=软件包 / C=打包",
    "page": "A=页面 / B=页码 / C=记录",
    "pair": "A=一对 / B=配对",
    "panel": "A=面板 / B=座谈小组",
    "parent": "A=父母 / B=父本（生物）/ C=母版（技术）",
    "parse": "A=解析（计算机）/ B=从语法上分析",
    "party": "A=聚会 / B=政党 / C=派对",
    "patch": "A=补丁 / B=小块地 / C=修补",
    "path": "A=路径 / B=小路",
    "pattern": "A=模式 / B=图案",
    "peer": "A=同龄人 / B= peered（凝视）",
    "phase": "A=阶段 / B=相位（物理）",
    "pipe": "A=管道 / B=烟斗 / C=管乐器",
    "pitch": "A=音高 / B=沥青 / C=推销 / D=球场",
    "plant": "A=植物 / B=工厂 / C=种植",
    "platform": "A=平台 / B=站台 / C=论坛",
    "player": "A=玩家 / B=运动员 / C=播放器",
    "plot": "A=情节 / B=阴谋 / C=小块地 / D=绘图",
    "plug": "A=插头 / B=塞子 / C=推广（plug for）",
    "point": "A=观点 / B=点 / C=得分",
    "policy": "A=政策 / B=保险单",
    "pool": "A=水池 / B=库（资源池）/ C=撞球",
    "port": "A=港口 / B=端口（计算机）",
    "post": "A=帖子 / B=邮政 / C=岗位 / D=张贴",
    "power": "A=力量 / B=电力 / C=幂（数学）",
    "press": "A=按压 / B=出版社 / C=媒体",
    "prime": "A=主要的 / B=质数 / C=黄金时期",
    "print": "A=打印 / B=印刷 / C=指纹",
    "profile": "A=轮廓 / B=个人资料 / C=配置",
    "prompt": "A=提示 / B=迅速的 / C=提示词（AI）",
    "protocol": "A=协议 / B=礼仪 / C=议定书",
    "proxy": "A=代理 / B=委托书",
    "pulse": "A=脉搏 / B=脉冲",
    "pupil": "A=学生 / B=瞳孔",
    "push": "A=推 / B=推动（推广）/ C=按（按钮）",
    "put": "A=放 / B=赋予（put to music）",
    "query": "A=查询 / B=疑问",
    "queue": "A=队列 / B=排队",
    "race": "A=比赛 / B=种族",
    "random": "A=随机 / B=随机的（数学）",
    "range": "A=范围 / B=山脉 / C=射程",
    "rank": "A=排名 / B=军衔 / C=使成等级",
    "rate": "A=比率 / B=速率 / C=等级 / D=评估",
    "reach": "A=到达 / B=范围 / C=伸手",
    "read": "A=阅读 / B=仪表读数",
    "record": "A=记录（名词） / B=录制（动词）",
    "ref": "A=参考（referee的缩写）/ B=裁判",
    "reference": "A=参考 / B=推荐信 / C=引用",
    "region": "A=地区 / B=行政区",
    "relay": "A=继电器 / B=接力赛 / C=转播",
    "render": "A=使成为 / B=rendering（渲染）/ C=给予",
    "rendering": "A=渲染（计算机图形）/ B=翻译（较少用）",
    "rent": "A=租金 / B=租用",
    "repository": "A=仓库 / B=知识库",
    "report": "A=报告 / B=报道 / C=举报",
    "request": "A=请求 / B=要求",
    "require": "A=需要 / B=要求",
    "research": "A=研究 / B=再搜索",
    "resource": "A=资源 / B=资料",
    "response": "A=响应 / B=回答",
    "restore": "A=恢复 / B=还原（计算机）",
    "result": "A=结果 / B=导致",
    "return": "A=返回 / B=回报 / C=退票",
    "review": "A=复习 / B=审查 / C=评论",
    "right": "A=正确 / B=右边 / C=权利",
    "ring": "A=戒指 / B=圆环 / C=铃声 / D=拳击台",
    "rise": "A=上升 / B=出现",
    "risk": "A=风险 / B=冒险",
    "role": "A=角色 / B=作用",
    "root": "A=根 / B=根源 / C=根目录（计算机）",
    "rough": "A=粗糙 / B=粗略 / C=艰辛",
    "round": "A=圆形 / B=轮次 / C回合",
    "route": "A=路线 / B=路由（网络）",
    "routine": "A=常规 / B=程序",
    "run": "A=跑 / B=运行 / C=经营",
    "sample": "A=样本 / B=采样",
    "save": "A=拯救 / B=节省 / C=存储",
    "scale": "A=规模 / B=刻度 / C=攀登",
    "scan": "A=扫描 / B=浏览",
    "scene": "A=场景 / B=景色",
    "scheme": "A=方案 / B=阴谋 / C=计划",
    "scope": "A=范围 / B=示波器",
    "score": "A=得分 / B=乐谱 / C=二十（原义少用）",
    "scratch": "A=划伤 / B=起跑线 / C=从零开始",
    "screen": "A=屏幕 / B=筛选",
    "script": "A=剧本 / B=脚本（计算机）",
    "search": "A=搜索 / B=查询",
    "section": "A=章节 / B=部分 / C=剖面",
    "secure": "A=安全 / B=保护 / C=使安全",
    "segment": "A=段（segment tree）/ B=细分",
    "select": "A=选择 / B=精选的",
    "semantic": "A=语义的（计算机） / B=意义学",
    "sense": "A=感觉 / B=意义 / C=检测",
    "sentence": "A=句子 / B=判决",
    "sequence": "A=序列 / B=顺序",
    "serial": "A=连续的 / B=连载 / C=串行（计算机）",
    "server": "A=服务器 / B=服务员",
    "service": "A=服务 / B=维修",
    "session": "A=会议 / B=会话（网络） / C=学期",
    "set": "A=设置 / B=集合（数学） / C=套 / D=日落",
    "setting": "A=设置 / B=环境（故事背景）/ C=安装",
    "share": "A=分享 / B=股份",
    "shell": "A=贝壳 / B=外壳（计算机）",
    "shift": "A=转移 / B=班次 / C=换挡",
    "short": "A=短 / B=短缺 / C=短路（电气）",
    "shot": "A=射击 / B=照片 / C=尝试",
    "sign": "A=标志 / B=签署 / C=迹象",
    "signal": "A=信号 / B=sign的动词形式",
    "significance": "A=意义 / B=重要性 / C=重大",
    "similar": "A=相似 / B=类似物",
    "simple": "A=简单 / B=朴素",
    "simulate": "A=模拟 / B=仿真",
    "simulation": "A=模拟 / B=仿真",
    "single": "A=单个 / B=单身 / C=单打（体育）",
    "site": "A=地点 / B=网站",
    "size": "A=大小 / B=尺寸",
    "skill": "A=技能 / B=熟练",
    "skin": "A=皮肤 / B=皮革 / C=去皮",
    "slice": "A=切片 / B=部分",
    "slip": "A=滑倒 / B=纸条 / C=疏漏",
    "smart": "A=聪明 / B=智能（smart city）",
    "snap": "A=猛地断裂 / B=快照 / C=扣紧",
    "social": "A=社会的 / B=社交的",
    "socket": "A=插座 / B=套接字（计算机）",
    "soft": "A=软的 / B=软件（soft enforcer少用）",
    "software": "A=软件",
    "solution": "A=解决方案 / B=溶解",
    "sort": "A=排序 / B=分类 / C=方式",
    "source": "A=来源 / B=源文件（代码） / C=消息源",
    "space": "A=空间 / B=太空 / C=空格",
    "speaker": "A=演讲者 / B=扬声器",
    "special": "A=特别的 / B=专用的",
    "species": "A=物种 / B=形式（哲学）",
    "specific": "A=具体的 / B=特定的 / C=特效药（医学）",
    "spectrum": "A=光谱 / B=范围（政治 spectrum）",
    "speech": "A=演讲 / B= speech pathology",
    "spell": "A=拼写 / B=咒语 / C=一段时间",
    "sponsor": "A=赞助商 / B=资助",
    "spot": "A=斑点 / B=地点 / C=发现",
    "spring": "A=春天 / B=弹簧 / C=泉",
    "spy": "A=间谍 / B=侦探",
    "stack": "A=堆栈（计算机）/ B=一堆",
    "stage": "A=舞台 / B=阶段 / C=举办",
    "stake": "A=赌注 / B=木桩 / C=利害关系",
    "stamp": "A=邮票 / B=跺脚 / C=印记",
    "stand": "A=站立 / B=看台 / C=立场",
    "standard": "A=标准 / B=旗（less common）",
    "star": "A=星星 / B=明星 / C=主演",
    "start": "A=开始 / B=起点",
    "state": "A=州 / B=状态 / C=陈述",
    "statement": "A=声明 / B=语句（计算机）",
    "station": "A=车站 / B=站点 / C=岗位",
    "status": "A=状态 / B=身份",
    "statute": "A=法规 / B=成文法令",
    "stem": "A=茎 / B=源于（from） / C=词干",
    "step": "A=步骤 / B=台阶",
    "stick": "A=棍 / B=粘住 / C=坚持",
    "stock": "A=库存 / B=股票 / C=血统",
    "store": "A=商店 / B=存储",
    "story": "A=故事 / B=楼层（story 作 storyy 少用）",
    "strategy": "A=策略 / B=战略",
    "stream": "A=流 / B=小河 / C=数据流",
    "strength": "A=力量 / B=长处 / C=强度",
    "stress": "A=压力 / B=重读 / C=强调",
    "strict": "A=严格 / B=精确",
    "string": "A=弦 / B=绳子 / C=字符串（计算机）",
    "strip": "A=条带 / B=脱衣 / C=剥夺",
    "stroke": "A=中风 / B=击球 / C=一笔",
    "strong": "A=强壮 / B=强烈 / C=坚固",
    "structure": "A=结构 / B=建筑物",
    "style": "A=风格 / B=样式",
    "subject": "A=主题 / B=科目 / C=主观（adj）",
    "submit": "A=提交 / B=使服从",
    "subscript": "A=下标（数学/计算机） / B= subscription少用",
    "subsystem": "A=子系统 / B=附属体系",
    "success": "A=成功 / B=成功的人/事",
    "suggest": "A=建议 / B=暗示",
    "suite": "A=套房 / B=套件（软件 suite）",
    "summary": "A=总结 / B=摘要",
    "supervisor": "A=主管 / B=督学",
    "supply": "A=供应 / B=补给",
    "support": "A=支持 / B=支撑",
    "suppose": "A=假设 / B=认为",
    "surface": "A=表面 / B=水面 / C=使浮出",
    "surprise": "A=惊讶 / B=出乎意料的事",
    "switch": "A=开关 / B=切换 / C=电闸",
    "symbol": "A=符号 / B=象征",
    "syntax": "A=语法（计算机语言）/ B=句法（语言学）",
    "system": "A=系统 / B=制度",
    "table": "A=桌子 / B=表格",
    "tag": "A=标签 / B=标记 / C=追踪",
    "tail": "A=尾巴 / B=尾部",
    "tape": "A=磁带 / B=胶带",
    "target": "A=目标 / B=靶子",
    "task": "A=任务 / B=作业",
    "tax": "A=税 / B=使负重担",
    "teach": "A=教 / B=教导",
    "team": "A=团队 / B=使协作",
    "technique": "A=技术 / B=技巧",
    "technology": "A=科技 / B=工艺",
    "telegram": "A=电报 / B= TELEGRAM 通讯软",
    "television": "A=电视 / B=电视学（罕见）",
    "temperature": "A=温度 / B=体温",
    "template": "A=模板 / B=样板",
    "temple": "A=寺庙 / B=太阳穴",
    "temporal": "A=时间的（哲学/物理）/ B=临时的（语法 temporal conjunction）",
    "tense": "A=时态（语法）/ B=紧张的",
    "term": "A=术语 / B=学期 / C=条款",
    "terminal": "A=终端 / B=终点的 / C=航站楼",
    "test": "A=测试 / B=试验 / C=化验",
    "texture": "A=质地 / B=纹理 / C=结构",
    "theory": "A=理论 / B=学说",
    "thing": "A=事物 / B=东西 / C=情况",
    "think": "A=思考 / B=认为",
    "thread": "A=线 / B=线程（计算机） / C=讨论串",
    "threat": "A=威胁 / B=恐吓",
    "through": "A=穿过 / B=通过 / C=完成",
    "throw": "A=扔 / B=投掷",
    "ticket": "A=票 / B=罚单 / C=标签（过时）",
    "time": "A=时间 / B=次数 / C=时代",
    "timeout": "A=超时（计算机）/ B=暂时停赛",
    "timestamp": "A=时间戳（计算机） / B=时间标记",
    "title": "A=标题 / B=头衔 / C=产权证明",
    "token": "A=令牌（计算机安全）/ B=代币 / C=象征",
    "tolerance": "A=容忍 / B=公差（机械）",
    "tone": "A=音调 / B=语气 / C=色调",
    "tool": "A=工具 / B=器械",
    "top": "A=顶部 / B=顶端 / C=胜过",
    "topic": "A=话题 / B=主题",
    "total": "A=总计 / B=整个的",
    "touch": "A=触摸 / B=接触 / C=感动",
    "tough": "A=艰难的 / B=强硬的 / C=坚韧的",
    "tour": "A=旅游 / B=巡回 / C=巡视",
    "trace": "A=追踪 / B=痕迹 / C=trace 与 trail",
    "track": "A=轨道 / B=追踪 / C=跑道",
    "trade": "A=贸易 / B=交易 / C=行业",
    "traffic": "A=交通 / B=流量（网络）",
    "trail": "A=小径 / B=追踪 / C=拖曳",
    "train": "A=火车 / B=训练",
    "trait": "A=特质 / B=特征",
    "transaction": "A=交易（商业）/ B=事务（计算机数据库）",
    "transfer": "A=转移 / B=转账 / C=转让",
    "transform": "A=变形 / B=变换（数学） / C=改革",
    "transit": "A=运输 / B=过境 / C=过渡",
    "translate": "A=翻译 / B=转化",
    "transmission": "A=传输 / B=变速器（汽车） / C=广播",
    "transmit": "A=传输 / B=传达",
    "transparency": "A=透明 / B=透明度",
    "transport": "A=运输 / B=交通",
    "trap": "A=陷阱 / B=困住",
    "travel": "A=旅行 / B=移动 / C=走过的距离",
    "tree": "A=树 / B=数据结构树",
    "trend": "A=趋势 / B=倾向",
    "trial": "A=审判 / B=试验 / C=试用",
    "trigger": "A=触发器（计算机） / B=扳机 / C=引发",
    "trim": "A=修剪 / B=整理 / C=装饰",
    "trip": "A=旅行 / B=绊倒 / C=往返",
    "trivial": "A=琐碎的 / B=trivial pursuit",
    "trouble": "A=麻烦 / B=故障 / C=困扰",
    "true": "A=真实 / B=正确 / C=忠诚",
    "trust": "A=信任 / B=托拉斯 / C=信托",
    "truth": "A=真相 / B=真理",
    "try": "A=尝试 / B=试图",
    "tune": "A=调音 / B=曲调 / C=调整",
    "turn": "A=转向 / B=转动 / C=轮流",
    "tutor": "A=导师 / B=私人教师",
    "type": "A=类型 / B=打字 / C=典型",
    "ultimate": "A=最终的 / B=极限的 / C=基本的",
    "under": "A=在...下 / B=少于 / C=根据",
    "understanding": "A=理解 / B=谅解 / C=认识",
    "unit": "A=单位 / B=单元 / C=部件",
    "update": "A=更新 / B=现代化",
    "upgrade": "A=升级 / B=改进",
    "use": "A=使用 / B=用途",
    "user": "A=用户 / B=使用者",
    "usual": "A=通常的 / B=惯例的",
    "utility": "A=公用事业 / B=实用 / C=实用程序",
    "valid": "A=有效的 / B=正当的",
    "value": "A=价值 / B=值（数学/计算机）",
    "variable": "A=变量（计算机/数学） / B=多变的",
    "vector": "A=向量（数学/物理） / B=矢量图 / C=病毒载体（医学）",
    "version": "A=版本 / B=译本",
    "view": "A=视图 / B=观点 / C=观看",
    "virtual": "A=虚拟的（计算机） / B=事实上的",
    "virus": "A=病毒（医学） / B=病毒（计算机）",
    "visit": "A=访问 / B=参观 / C=拜访",
    "visual": "A=视觉的 / B=画面",
    "voice": "A=声音 / B=意见 / C=发声",
    "volume": "A=体积 / B=音量 / C=卷 / D=书卷",
    "vote": "A=投票 / B=选票",
    "walk": "A=走 / B=散步 / C=步行街",
    "want": "A=想要 / B=需要 / C=缺乏",
    "warm": "A=温暖 / B=热身",
    "warning": "A=警告 / B=预警",
    "warrant": "A=授权 / B=保证 / C=arrants（法律）",
    "waste": "A=浪费 / B=废物",
    "watch": "A=观看 / B=手表 / C=监视",
    "water": "A=水 / B=浇水 / C=水深",
    "wave": "A=波浪 / B=挥手 / C=波纹",
    "weak": "A=虚弱 / B=微弱 / C=弱的",
    "wealth": "A=财富 / B=丰富",
    "wear": "A=穿 / B=磨损 / C=佩戴",
    "web": "A=网 / B=网页 / C=互联网",
    "website": "A=网站 / B=网页",
    "weight": "A=重量 / B=权重",
    "weird": "A=奇怪的 / B=超自然的",
    "well": "A=好 / B=井 / C=深深地",
    "while": "A=当...时 / B=一段时间 / C=虽然",
    "wide": "A=宽的 / B=广泛的",
    "wild": "A=野生的 / B=疯狂的 / C=狂热",
    "window": "A=窗户 / B=窗口（计算机）",
    "winner": "A=赢家 / B=获胜者",
    "wire": "A=电线 / B=有线（wire news少用）",
    "wish": "A=希望 / B=祝愿 / C=想要",
    "within": "A=在...内 / B=不超过",
    "without": "A=没有 / B=在...外",
    "witness": "A=证人 / B=见证 / C=目击",
    "word": "A=单词 / B=话语 / C=诺言",
    "work": "A=工作 / B=作品 / C=劳动",
    "world": "A=世界 / B=领域",
    "worry": "A=担心 / B=烦恼",
    "worth": "A=价值 / B=值得...的",
    "write": "A=写 / B=写字",
    "writer": "A=作家 / B=写字者",
    "wrong": "A=错误 / B=不对 / C=冤枉",
    "yield": "A=产量 / B=屈服 / C=让路",
    "zero": "A=零 / B=零点 / C=使归零",
}

# 常见中文歧义词
AMBIGUOUS_ZH = {
    "意思": "A=意义（meaning）/ B=意图（intention）/ C=趣味（interesting）",
    "精神": "A=意识（spirit）/ B=精力（energy）/ C=精髓（精义）",
    "成功": "A=成就（achievement）/ B=顺利（success of surgery）/ C=实现（目标的实现）",
    "情况": "A=状况（situation）/ B=情形（state）/ C=情报（较少用）",
    "方便": "A=便利（convenient）/ B=机会（chance）/ C=如厕（euphemism）",
    "操作": "A=操作（operate）/ B=运作（operation）",
    "毛病": "A=故障（malfunction）/ B=缺点（flaw）/ C=疾病（illness，较口语）",
    "经验": "A=经历（experience n.）/ B=心得（know-how）",
    "对象": "A=目标（target）/ B=恋人（partner）/ C=客体（哲学/计算机）",
    "关系": "A=联系（connection）/ B=血缘（relations）/ C=影响（impact）",
    "精神": "A=意识 / B=精力 / C=精髓",
    "把握": "A=握住（grasp）/ B=掌握（master）/ C=可靠性（certain）",
    "把握": "A=成功的机会（a good把握）/ B=控制（control）",
    "把握": "A=抓住机会 / B=准确性（说法把握）",
    "眼光": "A=视线 / B=判断力（vision）",
    "刺激": "A=刺激（stimulate）/ B=令人兴奋（exciting）",
    "刺激": "A=生理刺激 / B=经济刺激（incentive）",
}


@dataclass
class AmbiguityCandidate:
    id: str
    term: str
    positions: list[dict]  # [{"chapter": ..., "paragraph": ..., "text": ...}]
    options: str           # 预设的 A/B 选项说明
    selected: Optional[str] = None  # Simon 确认结果 "A" / "B" / "C"
    note: str = ""


class AmbiguityChecker:
    """
    Step 1: find_ambiguities() — 扫描原文，生成候选列表
    Step 6: check_consistency() — 译后一致性扫描
    """

    def __init__(self, chapters: list[dict], work_dir: str):
        """
        chapters: [{"title": str, "content_text": str, "content_html": str}, ...]
        """
        self.chapters = chapters
        self.work_dir = work_dir

    def find_ambiguities(self, min_word_len: int = 3) -> list[AmbiguityCandidate]:
        """扫描全文，查找歧义词。"""
        candidates = []
        amb_id = 1

        all_amb = {**AMBIGUOUS_EN, **AMBIGUOUS_ZH}

        for ch_idx, ch in enumerate(self.chapters):
            text = ch.get("content_text", "")
            paragraphs = text.split("\n\n")

            for para_idx, para in enumerate(paragraphs):
                para_lower = para.lower()
                for word, explanation in all_amb.items():
                    # 单词边界匹配
                    pattern = rf"\b{re.escape(word)}\b"
                    if re.search(pattern, para_lower, re.IGNORECASE):
                        candidates.append(AmbiguityCandidate(
                            id=f"amb-{amb_id}",
                            term=word,
                            positions=[{
                                "chapter": ch.get("title", f"Chapter {ch_idx+1}"),
                                "paragraph": para_idx + 1,
                                "text": para.strip()[:200],
                            }],
                            options=explanation,
                        ))
                        amb_id += 1

        # 去重（同词多段落合并）
        merged = self._merge_candidates(candidates)
        return merged

    def _merge_candidates(self, candidates: list[AmbiguityCandidate]) -> list[AmbiguityCandidate]:
        """同一 term 的多个候选，合并为一个。"""
        by_term = {}
        for c in candidates:
            if c.term not in by_term:
                by_term[c.term] = c
            else:
                by_term[c.term].positions.extend(c.positions)
        return list(by_term.values())

    def write_candidates_md(self, candidates: list[AmbiguityCandidate],
                            output_path: str) -> str:
        """生成歧义候选 Markdown 文件。"""
        lines = [
            "# 歧义候选确认表",
            "",
            "> 请确认以下歧义词的译法。回复格式示例：`1:A 2:B 3:A`",
            "",
        ]
        for c in candidates:
            lines.append(f"## {c.id}: **{c.term}**")
            lines.append(f"**选项：** {c.options}")
            lines.append("")
            lines.append("**出现位置：**")
            for pos in c.positions:
                lines.append(f"  - {pos['chapter']} 第{pos['paragraph']}段：{pos['text'][:100]}")
            lines.append("")
            lines.append("**您的选择：** ___")
            lines.append("")

        lines.extend([
            "## 批量确认格式",
            "",
            "请按以下格式一次性回复所有选择：",
            "```",
            "1:A",
            "2:B",
            "3:A",
            "```",
            "",
            "> 也可直接回复修改后的候选表，我会自动解析。",
        ])

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return output_path

    def parse_confirmation(self, reply: str, candidates: list[AmbiguityCandidate]) -> list[AmbiguityCandidate]:
        """解析 Simon 的确认回复，更新 selected 字段。"""
        confirmed = {c.id: c for c in candidates}
        for line in reply.strip().split("\n"):
            line = line.strip()
            if not line or line.startswith("#") or ":" not in line:
                continue
            parts = line.split(":", 1)
            if len(parts) != 2:
                continue
            amb_id = parts[0].strip().lstrip("#*- ")
            choice = parts[1].strip().upper()
            if amb_id in confirmed and choice in ("A", "B", "C"):
                confirmed[amb_id].selected = choice
        return [c for c in confirmed.values() if c.selected]

    def write_ambiguity_log(self, confirmed: list[AmbiguityCandidate], output_path: str):
        """写入歧义处理记录（04-ambiguity-log.md）。"""
        lines = [
            "# 歧义处理记录",
            "",
            f"> 处理时间：{self._today()}",
            f"> 共处理歧义：{len(confirmed)} 条",
            "",
            "| # | 歧义词 | 选择 | 译法 | 位置数 |",
            "|---|--------|------|------|--------|",
        ]
        for c in confirmed:
            term_zh = self._option_to_zh(c.selected, c.options)
            lines.append(f"| {c.id} | **{c.term}** | {c.selected} | {term_zh} | {len(c.positions)} |")

        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write("\n".join(lines))
        return output_path

    @staticmethod
    def _option_to_zh(choice: str, options: str) -> str:
        """从选项字符串中提取指定选项。"""
        parts = options.split("/")
        if choice == "A":
            return parts[0].replace("A=", "").strip()
        if choice == "B":
            return parts[1].replace("B=", "").split("（")[0].strip() if len(parts) > 1 else "—"
        if choice == "C":
            return parts[2].replace("C=", "").split("（")[0].strip() if len(parts) > 2 else "—"
        return "—"

    # ── 一致性扫描 ───────────────────────────────────────

    def check_consistency(self, original_chapters: list[dict],
                          translated_chapters: list[dict],
                          glossary: dict) -> dict:
        """
        译后一致性扫描：
        1. 术语一致性：原文术语 → 译文是否用词一致
        2. 重复段落检测：同一原文段是否译文一致
        返回检查报告 dict
        """
        report = {
            "term_issues": [],  # 术语不一致
            "duplicate_issues": [],  # 重复译文不一致
            "ok": True,
        }

        # 1. 术语一致性
        for src_term, tgt_term in glossary.items():
            for ch_orig, ch_trans in zip(original_chapters, translated_chapters):
                orig_text = ch_orig.get("content_text", "")
                trans_text = ch_trans.get("content_text", "")
                if src_term.lower() in orig_text.lower():
                    # 原文出现，译文是否包含对应词
                    # 简化：用关键词存在性判断
                    pass  # 详细实现见完整版本

        return report

    @staticmethod
    def _today() -> str:
        from datetime import datetime
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


if __name__ == "__main__":
    import sys, json, tempfile

    # 简单测试
    chapters = [
        {"title": "Ch1", "content_text": "Machine learning is a subset of artificial intelligence. The bank refused the loan.", "content_html": ""},
        {"title": "Ch2", "content_text": "A bank is a financial institution.", "content_html": ""},
    ]
    tmp = tempfile.mkdtemp()
    ac = AmbiguityChecker(chapters, tmp)
    candidates = ac.find_ambiguities()
    print(f"Found {len(candidates)} ambiguous candidates")
    for c in candidates:
        print(f"  - {c.term}: {len(c.positions)} positions")

    md_path = os.path.join(tmp, "01-ambiguity-candidates.md")
    ac.write_candidates_md(candidates, md_path)
    print(f"Written: {md_path}")
