# jiejiari

页面：**https://ying-zhang.cn/jiejiari/**

提供 2021–2027 年的国内节假日、周末和调休：过去五年、2026 年及未来一年。七个完整公历年，共 2556 天，包含 2024 年闰日。

- [年度索引](https://ying-zhang.cn/jiejiari/index.json)
- [2026 年 JSON](https://ying-zhang.cn/jiejiari/2026.json)
- [2027 年 JSON](https://ying-zhang.cn/jiejiari/2027.json)
- [全部年度](https://ying-zhang.cn/jiejiari/all.json)
- 每个年度也有 `2026.txt` 这样的 UTF-8 RFC 4180 风格 CSV 文件（UTF-8、逗号分隔、双引号转义，LF 行尾），后缀保留 `.txt`。CSV 列出全年每一天，并在 `dayOfYear` 列提供年内天数；另有标准 `2026.ics`，只包含放假和调休事件。

## 数据字段

每个年度 JSON 有 `schemaVersion: 2`、`year`、`complete`、`startDate`、`endDate`、`updatedAt`、`baseSchedule`、`sources` 和 `exceptions`。JSON 只列放假和调休，不重复列出普通工作日与周末；每个例外日含 `dayOfYear` 年内天数字段。客户端应先检查 `complete === true`，再使用基础星期规则和例外日。没有发布的年度不能当成已有完整安排。

```json
{
  "schemaVersion": 2,
  "year": 2026,
  "complete": true,
  "baseSchedule": {"workingWeekdays": [1, 2, 3, 4, 5], "weekendWeekdays": [6, 7]},
  "exceptions": [
    {"date": "2026-01-01", "type": "holiday", "name": "元旦"},
    {"date": "2026-01-04", "type": "makeup_workday", "name": "元旦"}
  ]
}
```

完整年度响应还包含 `startDate`、`endDate`、`updatedAt` 和政府公告 `sources`。上述例子只展示精简字段。

先按 ISO-8601 星期数推算默认类型：周一至周五为 `workday`，周六和周日为 `weekend`；再查找 `exceptions`，有例外就以该记录为准。例如上述 2026-01-01 在 `exceptions` 中是 `holiday`，2026-01-02 没有例外所以按普通工作日处理。例外类型为：

| 类型 | 含义 |
| --- | --- |
| `holiday` | 来源明确标记的放假日 |
| `makeup_workday` | 调休日 |

`holiday` 包含通知放假区间内的日期，不是法定带薪假日数量。与节日连休的普通周末，若通知和来源没有单独标记，仍保留 `weekend`；其 `isWorkday` 依然是 false。单位自己的轮班不在这个全国通用安排里。

年度索引提供每年总天数、例外数量及 JSON SHA256。TXT/CSV 是逐日展开的便捷版本；JSON 是给客户端使用的精简版本。所有文件均为静态文件，没有账号、Cookie 或服务端数据库依赖。

## 来源与许可

原始日期由 [NateScarlet/holiday-cn](https://github.com/NateScarlet/holiday-cn) 整理，采用 MIT 许可。`sources/` 保留固定提交的原始年度快照；`sources/snapshot.json` 记录提交 SHA 和核对时间，各年度的 `sources.notices` 保留对应国务院通知链接。原始 MIT 许可完整保存在 [LICENSE](LICENSE)。

构建时按完整公历年合并元旦跨年的条目，例如 2023 年安排里的 2022-12-31 会计入 2022 年文件。发现冲突、重复条目、类型错误或缺少七类年度节假日时停止生成，不把不完整数据伪装成完整年度。

## 维护

需要 Python 3.10+；更新上游快照时还需已登录的 GitHub CLI。

```sh
python scripts/fetch_sources.py --start-year 2021 --end-year 2027
python scripts/build_site.py
python -m unittest discover -s tests -v
```

推送 main 分支后，GitHub Pages 从根目录发布。仓库有 `.nojekyll`；不单独放置 `CNAME`，继承 ying-zhang.github.io 已绑定域名下的 `/jiejiari/` 路径。没有自动定时写入；新年度通知发布后，更新快照、重新生成并测试，再提交发布。
