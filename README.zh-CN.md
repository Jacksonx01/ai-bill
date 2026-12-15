# ai-bill

**AI 订阅与 API 花费的本地账本。把一堆套餐和预付额度到底每月花多少钱，
换算成一种货币算清楚，还提醒你哪个快到期——数据只存在你自己电脑上的
一个 JSON 文件里，不上传任何东西。**

**A local ledger for your AI subscriptions and API spend. See what all those
plans and prepaid credits actually cost you per month, in one currency, with
renewal reminders — stored in a single JSON file on your own machine.**

[English](README.md) · [中文](#快速开始)

Gemini Ultra 一个、ChatGPT Plus 一个、Grok 一个、Cursor 预付费再加 API
用量——「我一个月 AI 到底花多少钱」没人能凭记忆答上来。ai-bill 用一个
本地小账本记订阅和用量，生成月度报表：每个套餐的月均成本（年付按 12
个月摊）、每家 API 用量、换算成基准货币的总计、未来 30 天到期的续费。

- 零依赖，Python 3.9+，只用标准库
- 本地优先：一个 JSON 文件（默认 `~/.ai-bill.json`），无账号、无同步、
  无遥测，什么都不上传
- 钱算得老实：用 `Decimal` 计算；汇率只用**你自己给的**，某个货币没给
  汇率就警告并把这笔排除在总计外，绝不编一个汇率出来

## 快速开始

```bash
pip install ai-bill           # 发布到 PyPI 后
# 或从源码：
git clone https://github.com/Jacksonx01/ai-bill.git
cd ai-bill && pip install -e .
```

```bash
ai-bill add-sub "ChatGPT Plus" --price 20 --currency USD --cycle monthly --renews 2027-01-15
ai-bill add-sub "Seoul AI Plan" --price 29000 --currency KRW --cycle monthly --renews 2026-12-28
ai-bill add-usage "OpenAI API" --amount 3.42 --currency USD --date 2026-12-01 --note embeddings
ai-bill report --month 2026-12 --base USD --rate KRW=0.00072
ai-bill list
```

`--rate KRW=0.00072` 的意思是 1 韩元 = 0.00072 美元（基准货币）。每个
额外货币重复一次 `--rate`。`--file 路径` 可以换账本文件，先拿自带示例
试玩、不动你的真实数据：

```bash
ai-bill --file examples/ledger.json report --month 2026-12 --base USD --rate KRW=0.00072 --today 2026-12-15
```

输出包含：订阅月均成本（年付 240 美元摊成每月 20）、当月每家 API 用量、
总计 79.40 美元、未来 30 天内到期的续费提醒。完整输出见英文 README。

## 命令一览

| 命令 | 作用 |
|------|------|
| `ai-bill add-sub 名称 --price 金额 [--currency USD] [--cycle monthly\|yearly] [--renews 日期]` | 新增或更新订阅（同名覆盖） |
| `ai-bill add-usage 名称 --amount 金额 [--currency USD] [--date 日期] [--note 备注]` | 记一笔 API/用量支出（日期默认今天） |
| `ai-bill report [--month YYYY-MM] [--base USD] [--rate 代码=汇率 ...]` | 月度报表：总计 + 近期续费 |
| `ai-bill list` | 查看订阅和最近 10 笔用量 |

全局参数 `--file 路径` 放在子命令前后都可以，用来指定账本文件。

## 边界，说清楚

- 数字要你自己录入；ai-bill 不连各家的账单 API，也不读邮箱收据。
- 汇率是你给多少算多少，给的是旧汇率，总计就是旧的。
- 这是个人账本，不是财务软件：不管税、发票和复式记账。

## 贡献与许可证

见 [CONTRIBUTING.md](CONTRIBUTING.md)。MIT 许可证，见 [LICENSE](LICENSE)。
