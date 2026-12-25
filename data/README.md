# 实验数据说明

本目录是老师下发的三份影片数据在导入前使用的 UTF-8 规范副本。数据内容、主键和关系端点均来自老师提供的文件，未增删记录。

| 文件 | 导入标签 | 忽略前导行 | 有效记录 | 列 |
| --- | --- | ---: | ---: | --- |
| `person.csv` | 点 `person` | 2 | 665 | `id, name, born, poster_image` |
| `movie.csv` | 点 `movie` | 2 | 54 | `id, title, tagline, summary, poster_image, duration, rated` |
| `produce.csv` | 边 `produce`（`person → movie`） | 0 | 60 | `人物 id, 电影 id` |

`person.csv` 与 `movie.csv` 的前两行是 `LABEL=...` 和字段类型说明，所以 TuGraph Browser 导入时从第 2 行开始（从 0 计数）；`produce.csv` 没有表头，从第 0 行开始。

## 清洗与核对

- `person.csv` 原有 4 行含非 UTF-8 字节，另有若干人名使用了 `??` / `?3` 等转码损坏的重音字母。生成规范副本时，按演员/电影人的通行拼写修复了 17 条人名（只改 `name` 的显示字符），ID、出生年、图片 URL 未改；全文件统一为 UTF-8。
- `movie.csv`、`produce.csv` 内容未改，仅统一 CSV 写出格式。
- 665 个 person ID 唯一、54 个 movie ID 唯一、60 个 `(person, movie)` 对唯一且不重复。
- 60 条边的两个端点全部能在对应点文件中找到；45 位人物、36 部电影至少参与/拥有 1 条制作关系；620 位人物、18 部电影没有制作关系。
- 清洗和校验由 `scripts/prepare_teacher_data.py` 完成；完整统计与 SHA-256 见 `artifacts/dataset_validation.json`。

| 文件 | SHA-256 |
| --- | --- |
| `person.csv` | `124475ef84ceaff40ab4717d92e0590a76d9ea9599c0c5b304799e47c486956a` |
| `movie.csv` | `b1f678b574e8a562b54ea608b54d49c84f9d7104c7ce6e88cda46e4139c3e87f` |
| `produce.csv` | `f31c2520af6b1c8698194cde521400997ec99abb90b721b771e81acb001bcf08` |
