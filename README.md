# cn_holidays

页面：**https://ying-zhang.cn/cn_holidays/**

提供 2021–2027 年的国内节假日、周末和调休补班：过去五年、2026 年及未来一年。七个完整公历年，共 2556 天，包含 2024 年闰日。

- [年度索引](https://ying-zhang.cn/cn_holidays/index.json)
- [2026 年 JSON](https://ying-zhang.cn/cn_holidays/2026.json)
- [2027 年 JSON](https://ying-zhang.cn/cn_holidays/2027.json)
- [全部年度](https://ying-zhang.cn/cn_holidays/all.json)
- 每个年度也有 `2026.txt` 这样的 UTF-8 制表符分隔纯文本，未命名的普通日期以 `-` 占位。

## 数据字段

每个年度 JSON 有 `schemaVersion`、`year`、`complete`、`startDate`、`endDate`、`updatedAt`、`sources`、`days`。客户端应先检查 `complete === true`，再读取日期。没有发布的年度不能当成已有完整安排。

```json
{"date":"2026-01-04","weekday":7,"type":"makeup_workday","name":"元旦","isWorkday":true,"isOffDay":false}
```

`weekday` 使用 ISO-8601：周一 1，周日 7。`isWorkday` 可直接用于工作日判断，已包含调休。`type` 分别为：

| 类型 | 含义 |
| --- | --- |
| `workday` | 普通平日工作日 |
| `weekend` | 未被来源另行标注的普通周末 |
| `holiday` | 来源明确标记的放假日 |
| `makeup_workday` | 调休补班日 |

`holiday` 包含通知放假区间内的日期，不是法定带薪假日数量。与节日连休的普通周末，若通知和来源没有单独标记，仍保留 `weekend`；其 `isWorkday` 依然是 false。单位自己的轮班不在这个全国通用安排里。

年度索引提供各文件的 SHA256。所有 JSON 和纯文本均为静态文件，没有账号、Cookie 或服务端数据库依赖。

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

推送 main 分支后，GitHub Pages 从根目录发布。仓库有 `.nojekyll`；不单独放置 `CNAME`，继承 ying-zhang.github.io 已绑定域名下的 `/cn_holidays/` 路径。没有自动定时写入；新年度通知发布后，更新快照、重新生成并测试，再提交发布。
