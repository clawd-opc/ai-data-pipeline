# ai-data-pipeline

**数据进来，AI自动分类、去重、提取关键信息，出来就是干净的。**

---

## 痛点

你每天面对的数据管道长这样：

```
RSS源 → 数据库（原封不动）
CSV文件 → 报表（手工整理）
新闻抓取 → Excel（200条，一条条看）
```

问题是——**数据搬过去了，但没加工。** 200条新闻哪条关于科技、哪条关于财经？哪些是重复的？有效信息藏在哪？还是得人肉过一遍。

**ai-data-pipeline 多了一层 AI**：数据进来 → AI分类 → 关键信息提取 → 语义去重 → 干净的结构化输出。

---

## 它能干什么

- **自动分类** — 新闻/评论/报告进来，自动打上"科技""财经""健康"标签
- **关键信息提取** — 标题提炼、50字摘要、关键词、情感判断（正面/负面/中性）
- **语义去重** — "苹果发新手机"和"Apple推出新iPhone"是同一条，不会出现两次
- **多源采集** — RSS订阅、CSV/JSON文件、纯文本，三种输入一口进
- **结构化输出** — JSON（程序用）、Markdown报告（人看）、CSV（Excel打开）

---

## Quick Start

```bash
git clone https://github.com/clawd-opc/ai-data-pipeline.git
cd ai-data-pipeline
python3 -m venv venv && source venv/bin/activate
pip install -e .
python3 examples/demo.py
```

demo 跑的是：10条新闻 → 分类 + 提取关键信息 + 去重 → 输出 JSON + Markdown 报告。

---

## 三阶段 Pipeline

```
数据采集                AI 处理                 结构化输出
(Source)              (Processor)              (Sink)
    │                     │                       │
    ├─ RSS订阅            ├─ 自动分类              ├─ JSON 文件
    ├─ CSV/JSON 文件      ├─ 关键信息提取          ├─ Markdown 报告
    └─ 纯文本             ├─ 语义去重              └─ CSV
                          └─ 关键词过滤
```

### 10 秒上手

```python
from ai_data_pipeline import Pipeline
from ai_data_pipeline.sources.file_source import csv_fetch
from ai_data_pipeline.processors import classify, extract, deduplicate
from ai_data_pipeline.sinks import json_sink, markdown_sink

pipe = Pipeline(name="my-pipeline")

# 数据来源：CSV 文件
pipe.add_source(csv_fetch, "news.csv")

# AI 处理：分类 → 提取关键信息 → 去重
pipe.add_processor(classify, categories=["tech", "finance", "health", "other"])
pipe.add_processor(extract)
pipe.add_processor(deduplicate, threshold=0.85)

# 输出：JSON + Markdown 报告
pipe.add_sink(json_sink, "output.json")
pipe.add_sink(markdown_sink, "report.md")

result = pipe.run()
print(f"输入 {result['items_collected']} 条，输出 {result['items_after_processing']} 条")
```

---

## 效果展示

### 处理前：CSV 原始数据

```
name,text
"苹果发布新手机","Apple 今日发布 iPhone 18 Pro Max..."
"美联储加息","美联储宣布加息 25 个基点..."
"Apple Inc. 推出 iPhone 18","Apple Inc. 今日正式推出全新 iPhone 18 系列..."
```

### 处理后：结构化输出

```json
[
  {
    "extracted_title": "苹果发布 iPhone 18 Pro Max",
    "category": "tech",
    "summary": "Apple 发布搭载 M5 Ultra 芯片的 iPhone 18 Pro Max，起售价 9999 元。",
    "keywords": ["Apple", "iPhone 18", "AI 芯片", "M5 Ultra"],
    "sentiment": "neutral"
  }
]
```

重复的那条 "Apple Inc. 推出 iPhone 18" 被语义去重干掉了——说的是同一件事，只留一条。

---

## 不依赖 API 也能跑

没有 OpenAI key？分类和提取退回到规则模式——基于关键词和文本特征。

> ⚠️ 规则模式下关键词提取基于词频统计，**中文关键词质量有限**（无分词器，整句短语可能被当成一个词）。
> 建议生产环境接 API 或用 `pip install jieba` 改善中文分词。

装 `sentence-transformers`（`pip install sentence-transformers`）后，语义去重走本地模型，所有数据不出你服务器。

接了 API 就升级到完整 AI 模式——GPT-4.1-mini 做分类和提取，OpenAI embedding 做去重。

---

## 不放什么

- ❌ 通用网页爬虫（法律风险，不做）
- ❌ 实时流处理（V0.1 是批处理）
- ❌ Web UI（UNIX 哲学：做好一件事）
- ❌ 数据库写入（输出是文件，你可以自己导）
- ❌ 刃家真实数据源和业务配置

---

## 依赖

| 包 | 用途 | 必选 |
|----|------|------|
| feedparser | RSS 订阅解析 | ✅ |
| numpy | 向量计算 | ✅ |
| sentence-transformers | 本地语义去重 | 可选 |
| openai | 远程分类/提取/去重 | 可选 |

---

**刃家** — 给数据流装上 AI 大脑。

[renjia.chat](https://renjia.chat)
