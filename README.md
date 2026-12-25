# 实验1：图数据库 TuGraph 实验报告

> **实验一**：图数据库 TuGraph 简介 —— 部署、建模、数据导入、增删改查与聚合查询。
>
> **数据**：老师提供的 `person.csv`、`movie.csv`、`produce.csv`，共 665 个人物、54 部电影、60 条制作关系。
>
> **公开版说明**：报告中的云账号、实例 ID、主机名、公网/私网 IP、云盘 ID 等敏感信息已用不透明色块遮盖或裁剪；密码、SSH 密钥等不进入仓库。截图均为本次在阿里云 ECS 的 TuGraph 4.5.0 中实际运行所得。
>
> **公开仓库**：<https://github.com/guobingyin/tugraph-homework-1>

## 目录

1. [实验目的与总体结果](#1-实验目的与总体结果)
2. [实验环境与 TuGraph 部署](#2-实验环境与-tugraph-部署)
3. [图模型设计与数据导入](#3-图模型设计与数据导入)
4. [增删改查（CRUD）](#4-增删改查crud)
5. [自设计聚合查询](#5-自设计聚合查询)
6. [问题、总结与复现材料](#6-问题总结与复现材料)

## 1. 实验目的与总体结果

本次实验使用老师提供的电影数据，在阿里云 ECS 上运行 TuGraph 4.5.0，完成以下内容：

1. 部署并登录 TuGraph，熟悉 Browser 的图项目、模型定义、数据导入和语句查询界面；
2. 用属性图建立人物点 `person`、电影点 `movie` 以及“人物制作电影”的有向边 `produce`，批量导入三份 CSV；
3. 用 Cypher 完成节点和关系的增、删、改、查，并在清理测试数据后核对原图规模；
4. 自行设计聚合查询：统计每位制片人参与制作的电影数并取 Top 10；另外按电影分级统计影片数量和平均时长。

| 实验要求 | 本次实际完成情况 |
|---|---|
| 启动 TuGraph 平台、描述部署步骤、展示登录截图 | ECS 上 Docker 容器运行 TuGraph 4.5.0；修改默认口令后经 SSH 隧道登录 Browser（图 1、图 2） |
| 模型建立、数据导入、增删改查并截图 | 建立 2 类点、1 类边；导入 665 + 54 + 60 条，三项错误均为 0；完整 CRUD 实测成功（图 3–图 18） |
| 自己设计一个聚合查询并截图 | Top 10 制片人统计 + 按分级统计平均时长，均在 TuGraph 中返回真实结果（图 19–图 21） |

**一句话结果：** `person` 有 **665** 个点，`movie` 有 **54** 个点，`produce` 有 **60** 条边；测试点/边创建、查询、修改、删除后，图恢复为 665 / 54 / 60。

## 2. 实验环境与 TuGraph 部署

### 2.1 实验环境

| 项目 | 配置 |
|---|---|
| 云平台 | 阿里云 ECS 免费试用实例，华东1（杭州） |
| 实例规格 | 经济型 e，4 vCPU / 8 GiB，系统盘 ESSD Entry 40 GiB |
| 操作系统 | Ubuntu 22.04.5 LTS（x86_64） |
| 容器引擎 | Docker 29.1.3 |
| 图数据库 | TuGraph 4.5.0 Mini Runtime（CentOS 7 官方镜像包） |
| 图项目 | `movie_graph` |
| 访问方式 | TuGraph 三个端口只绑定 ECS 的 127.0.0.1，经 SSH 隧道转发到本机浏览器 |

在 ECS 控制台确认实例状态为“运行中”。图 1 中账号、实例 ID、主机名、公私网 IP、云盘 ID 等均用不透明灰色色块遮盖，只保留运行状态、地域、操作系统、核数内存等环境信息。

![图1 阿里云 ECS 试用实例运行状态（账号、实例 ID、主机名、IP、云盘 ID 已脱敏）](docs/images/fig01_ecs_running.png)

> 图 1　阿里云 ECS 实例运行中：Ubuntu 22.04，4 核 8 GiB。

### 2.2 安装 Docker 并启动 TuGraph

在 ECS 上安装发行版自带的 `docker.io`（对应 `deploy/01_install_docker.sh`）：

```bash
sudo apt-get update -y
sudo apt-get install -y docker.io
sudo systemctl enable --now docker
docker --version
```

实际版本为 Docker 29.1.3，服务状态 `active`。随后从 TuGraph 官方 OSS 下载 4.5.0 mini runtime 镜像包，校验 SHA-256 后导入 Docker（对应 `deploy/02_load_tugraph_image.sh`）：

```bash
curl -fL --retry 5 -o /root/tugraph-mini-runtime-centos7-4.5.0.tar \
  https://tugraph-web.oss-cn-beijing.aliyuncs.com/tugraph/tugraph-4.5.0/tugraph-mini-runtime-centos7-4.5.0.tar
sha256sum /root/tugraph-mini-runtime-centos7-4.5.0.tar
# ce43c2724dab96f367e4b0d7334a01241c478764339c4f4c528e0433517741cb
docker load -i /root/tugraph-mini-runtime-centos7-4.5.0.tar
```

启动容器时挂载数据、日志目录，7070 为 Browser HTTP、7687 为 Bolt、9090 为 REST/RPC。三个端口都只绑定 ECS 回环地址，避免数据库直接暴露到公网（对应 `deploy/03_run_tugraph.sh`）：

```bash
mkdir -p /root/tugraph/data /root/tugraph/log
docker run -d --name tugraph_demo --restart unless-stopped \
  -p 127.0.0.1:7070:7070 -p 127.0.0.1:7687:7687 -p 127.0.0.1:9090:9090 \
  -v /root/tugraph/data:/var/lib/lgraph/data \
  -v /root/tugraph/log:/var/log/lgraph_log \
  reg.docker.alibaba-inc.com/fma/tugraph-mini-runtime-centos7:4.5.0
```

服务日志出现 `Listening for RPC on port 9090`、`Listening for REST on port 7070`、`Server started.`，浏览器返回 HTTP 200。本机通过 SSH 隧道访问：本机 17070→ECS 7070、17687→ECS 7687、19090→ECS 9090（脚本 `deploy/04_local_ssh_tunnel.sh`，真实地址和密钥不入库）。登录用户名 `admin`，首次登录后按提示将默认口令改为随机强密码；图 2 只显示掩码圆点，不含口令明文。

![图2 TuGraph 登录页面：本地隧道地址、管理员账号和口令掩码](docs/images/fig02_login.png)

> 图 2　TuGraph 登录界面。地址为本机 SSH 转发端口，口令显示为掩码。

## 3. 图模型设计与数据导入

### 3.1 数据来源与核对

三份 CSV 由老师提供。导入前先做只读核对：检查 ID 唯一性、关系端点是否存在、字段类型与空值。`person.csv` 有 4 行含非 UTF-8 字节，且 17 条人名存在转码损坏的重音字符；生成 UTF-8 导入副本时只按通行拼写修复这 17 条人名的显示字符，不改 ID、出生年、图片 URL 或任何关系。清洗脚本为 `scripts/prepare_teacher_data.py`，完整统计见 `artifacts/dataset_validation.json`。

| 文件 | 标签 | 起始行（0 起） | 有效记录 | 列映射 |
|---|---|---|---:|---|
| `person.csv` | 点 `person` | 2 | 665 | `id → id`，`name → name`，`born → born`，`poster_image → poster_image` |
| `movie.csv` | 点 `movie` | 2 | 54 | `id,title,tagline,summary,poster_image,duration,rated` 按列顺序映射到同名属性 |
| `produce.csv` | 边 `produce` | 0 | 60 | 第 1 列 `→ SRC_ID`（person），第 2 列 `→ DST_ID`（movie） |

前两份点文件的第一行是 `LABEL=...`、第二行是字段类型说明，所以导入从第 2 行开始；`produce.csv` 第一行就是数据（例如 `13,130` 表示人物 13 制作电影 130），无属性列。

### 3.2 图模型

按老师 PPT 的示例模型建立 `person —produce→ movie`：

| 属性 | 数据类型 | 说明 |
|---|---|---|
| `id` | INT32 | `person` 的主键，人物编号 |
| `name` | STRING | 人物姓名 |
| `born` | INT32 | 出生年份（源文件标为可选，665 条均有值） |
| `poster_image` | STRING | 人物图片 URL（源文件标为可选，665 条均有值） |

`person` 点类型定义界面见图 4。

| 属性 | 数据类型 | 说明 |
|---|---|---|
| `id` | INT32 | `movie` 的主键，电影编号 |
| `title` | STRING | 电影标题 |
| `tagline` | STRING | 宣传语 |
| `summary` | STRING | 剧情简介 |
| `poster_image` | STRING | 海报图片 URL |
| `duration` | INT32 | 时长（分钟） |
| `rated` | STRING | 电影分级：R、PG-13、PG、G、NR |

`movie` 点类型定义界面见图 5。边类型 `produce` 无属性，方向为 `person → movie`，每个 `(person.id, movie.id)` 对唯一。

先建立两个点类型，然后建立无属性的边类型。TuGraph Browser 的“添加边类型”表单默认带一行空属性，留空直接保存会提示 `创建失败Illegal field type:`；改用 TuGraph 内置 Cypher 过程建立无属性边标签：

```cypher
CALL db.createEdgeLabel('produce', '[["person","movie"]]')
```

返回“执行结果1 成功”。回到“模型定义”画布，点类型 2、边类型 1，`produce` 箭头从 person 指向 movie（图 3）。

![图3 movie_graph 模型定义完成：person —produce→ movie](docs/images/fig03_model.png)

> 图 3　TuGraph 模型画布：点类型 2（person、movie），边类型 1（produce，person→movie）。

![图4 person 点类型的属性定义表单：id、name、born、poster_image](docs/images/fig04_person_schema.png)

> 图 4　`person` 点类型定义。

![图5 movie 点类型的属性定义表单：id、title、tagline、summary、poster_image、duration、rated](docs/images/fig05_movie_schema.png)

> 图 5　`movie` 点类型定义。

### 3.3 数据导入与结果核对

在 `movie_graph` 的“数据导入”页面选择分隔符逗号，依次上传三份 CSV，选择标签、起始行、列映射后点击“导入”。

![图6 person.csv 导入成功：总数 665，插入 665，错误 0，冲突 0](docs/images/fig06_import_person.png)

> 图 6　`person.csv`：导入 665 个 person 顶点，错误 0、索引冲突 0。

![图7 movie.csv 导入成功：总数 54，插入 54，错误 0，冲突 0](docs/images/fig07_import_movie.png)

> 图 7　`movie.csv`：导入 54 个 movie 顶点，错误 0、索引冲突 0。

![图8 produce.csv 边映射：标签 produce，起点类型 person，终点类型 movie，SRC_ID/DST_ID](docs/images/fig08_import_produce_mapping.png)

> 图 8　`produce.csv` 的边导入配置：起点 person → 终点 movie，第 1、2 列分别为 SRC_ID、DST_ID。

![图9 produce.csv 导入成功：总数 60，插入 60，错误 0，冲突 0](docs/images/fig09_import_produce.png)

> 图 9　`produce.csv`：导入 60 条 produce 边，错误 0、索引冲突 0。

导入完成后在“语句查询”中分别计数：

```cypher
MATCH (p:person) RETURN count(p) AS person_count;
MATCH (m:movie) RETURN count(m) AS movie_count;
MATCH ()-[r:produce]->() RETURN count(r) AS produce_count;
```

三次实际返回 `person_count = 665`、`movie_count = 54`、`produce_count = 60`，与 CSV 有效记录数和“导入成功”页完全一致。直接沿关系查询电影 *The Matrix* 的制作人，返回 `Joel Silver | The Matrix`，说明边方向与数据正确（图 10）。

```cypher
MATCH (p:person)-[:produce]->(m:movie {title: 'The Matrix'})
RETURN p.name AS producer, m.title AS movie;
```

![图10 关系查询：The Matrix 的制作人为 Joel Silver](docs/images/fig10_query_matrix.png)

> 图 10　沿 `person -[:produce]-> movie` 查询 *The Matrix* 的制作人员。

## 4. 增删改查（CRUD）

为不污染老师的数据，新增一个与原有 665 个 ID 不冲突的测试人物 `id=999901`，再给它连一条 `produce` 边，完成修改、查询和删除，最后删除测试边和测试点。

### 4.1 增：新增测试人物

```cypher
CREATE (p:person {id: 999901, name: 'Test Producer', born: 1990,
                 poster_image: 'test_poster.jpg'})
RETURN p.id AS id, p.name AS name, p.born AS born;
```

![图11 CREATE 新增 person：返回 id=999901、name=Test Producer、born=1990](docs/images/fig11_create_person.png)

> 图 11　CREATE 新增测试人物，返回新节点的三个属性。

### 4.2 查：按主键读回测试人物

```cypher
MATCH (p:person {id: 999901})
RETURN p.id AS id, p.name AS name, p.born AS born, p.poster_image AS poster;
```

![图12 MATCH 查询测试人物：返回 999901、Test Producer、1990、test_poster.jpg](docs/images/fig12_read_person.png)

> 图 12　READ：按主键返回测试人物及其全部属性。

### 4.3 增：新增制作关系

```cypher
MATCH (p:person {id: 999901}), (m:movie {id: 1})
CREATE (p)-[r:produce]->(m)
RETURN p.name AS producer, type(r) AS relation, m.title AS movie;
```

![图13 CREATE 新增 produce 关系：Test Producer → The Matrix](docs/images/fig13_create_edge.png)

> 图 13　CREATE 新增测试制作关系，`type(r)=produce`。

### 4.4 改：更新测试人物属性并验证关系仍可读

```cypher
MATCH (p:person {id: 999901})
SET p.name = 'Test Producer Updated', p.born = 1991
RETURN p.id AS id, p.name AS name, p.born AS born;
```

![图14 SET 更新测试人物：name 变为 Test Producer Updated，born 变为 1991](docs/images/fig14_update_person.png)

> 图 14　UPDATE：`SET` 修改测试人物的 `name` 与 `born`。

```cypher
MATCH (p:person {id: 999901})-[r:produce]->(m:movie)
RETURN p.name AS producer, type(r) AS relation, m.title AS movie;
```

![图15 更新后再读：Test Producer Updated 仍通过 produce 关系连接到 The Matrix](docs/images/fig15_read_after_update.png)

> 图 15　更新后经关系读回：新姓名已生效，关系方向和电影值保持不变。

### 4.5 删：先删测试边，再删测试点并核验

```cypher
MATCH (p:person {id: 999901})-[r:produce]->(m:movie {id: 1})
DELETE r;
```

![图16 DELETE 测试边：摘要 deleted 0 vertices, deleted 1 edges](docs/images/fig16_delete_edge.png)

> 图 16　先删除测试 `produce` 边，摘要显示删除 0 个点、1 条边。

```cypher
MATCH (p:person {id: 999901})
DELETE p;
```

![图17 DELETE 测试点：摘要 deleted 1 vertices, deleted 0 edges](docs/images/fig17_delete_person.png)

> 图 17　再删除测试 person 节点，摘要显示删除 1 个点、0 条边。

清理后再次查询 `count(p)`：测试点剩余数为 **0**；全图 `person` 恢复为 **665**、`produce` 恢复为 **60**，与导入后的原始图一致。

![图18 删除后核验：remaining_test_person = 0](docs/images/fig18_delete_verified.png)

> 图 18　清理后测试人物剩余数量为 0；重新计数 person=665、produce=60。

## 5. 自设计聚合查询

### 5.1 主查询：制片人作品数量 Top 10

**业务问题：** 在这份电影制作关系数据中，哪些制片人参与制作的电影最多？

分组依据是制片人姓名对应的节点 `p`，对其通过 `produce` 边连接的每部不同电影计数。Cypher 中没有单独的 `GROUP BY`，`RETURN` 中的 `count(DISTINCT m)` 是聚合函数，未聚合的 `p.name` 自动成为分组键；再用 `ORDER BY movie_count DESC, producer ASC` 按作品数从多到少、姓名升序排列，取前 10。

```cypher
MATCH (p:person)-[:produce]->(m:movie)
RETURN p.name AS producer, count(DISTINCT m) AS movie_count
ORDER BY movie_count DESC, producer ASC
LIMIT 10;
```

![图19 自设计聚合查询：制片人作品数 Top 10（结果列表上半部分）](docs/images/fig19_aggregate_producers.png)

> 图 19　聚合查询：制片人作品数 Top 10 的语句与第 1–4 行结果（面板可滚动）。

![图20 制片人作品数 Top 10（向下滚动后的结果：Christopher Nolan 至 Alfonso Cuarón）](docs/images/fig20_aggregate_producers_more.png)

> 图 20　同一查询结果向下滚动：第 3–10 行，包含计数为 2 和 1 的制片人。

完整结果为：

| 制片人（producer） | 去重电影数（movie_count） |
|---|---:|
| Bob Weinstein | 4 |
| Harvey Weinstein | 4 |
| Christopher Nolan | 3 |
| Joel Silver | 3 |
| Peter Jackson | 3 |
| Francis Ford Coppola | 2 |
| Gary Kurtz | 2 |
| George Lucas | 2 |
| Adam McKay | 1 |
| Alfonso Cuarón | 1 |

结果解读：

- Bob Weinstein 与 Harvey Weinstein 各参与 **4 部**电影，并列第一；
- Christopher Nolan、Joel Silver、Peter Jackson 各 **3 部**；Francis Ford Coppola、Gary Kurtz、George Lucas 各 **2 部**；
- 计数为 1 的制片人很多，第 9、10 行只是按姓名升序在并列者中取出的前两名，并非只有两人只参与 1 部；
- 60 条 `produce` 边对应 45 位有制作关系的人物和 36 部有制作人员的电影，另有 620 位人物、18 部电影在图里是孤立点。这说明“实体总数”和“参与过制作关系的人数”不同，统计时必须从关系模式出发。

### 5.2 扩展聚合：按电影分级统计数量和平均时长

再按影片分级 `rated` 分组，使用 `count(m)` 统计影片数、`avg(m.duration)` 计算平均片长（分钟）：

```cypher
MATCH (m:movie)
RETURN m.rated AS rated, count(m) AS movie_count, avg(m.duration) AS avg_duration
ORDER BY movie_count DESC;
```

![图21 按电影分级聚合：R、PG-13、PG、G、NR 的数量与平均时长](docs/images/fig21_aggregate_rating.png)

> 图 21　按 `rated` 分组：影片数量、平均时长（界面显示完整浮点值）。

| 分级 rated | 电影数 movie_count | 平均时长 avg_duration（分钟，四舍五入到两位） |
|---|---:|---:|
| R | 29 | 129.97 |
| PG-13 | 14 | 139.43 |
| PG | 9 | 105.67 |
| G | 1 | 88.00 |
| NR | 1 | 96.00 |

R 级影片最多（29/54，约 53.7%）；PG-13 级平均时长最高（约 139.43 分钟），PG 级约 105.67 分钟。G 和 NR 各只有 1 部，样本极小，不能据此推断总体特征。上述平均值均由 TuGraph 实际计算结果四舍五入得到。

## 6. 问题、总结与复现材料

### 6.1 遇到的问题与处理

| 现象 | 原因与处理 |
|---|---|
| 点文件前两行不是数据，直接导入会报类型/格式错误 | `person.csv`、`movie.csv` 首行是 `LABEL=...`、次行是类型声明，Browser 中“从第 2 行开始”并手工映射列。`produce.csv` 首行就是边数据，从第 0 行开始。 |
| 源 `person.csv` 有 4 行非 UTF-8 字节，人名显示乱码 | 仅把编码规范为 UTF-8；17 条损坏的重音人名按通行拼写修复显示字符，ID 和关系端点逐一校验不变。导入后 665 条全部成功、0 错误。 |
| 建 `produce` 边时 Browser 提示 `创建失败Illegal field type:` | `produce` 是无属性的边，表单却默认带一行空属性且无法删除最后一行。改用 `CALL db.createEdgeLabel('produce', '[["person","movie"]]')` 创建，再在模型画布确认箭头 `person → movie`。 |
| 删一个有边的节点是否会连带删除边 | 本次显式先 `DELETE r` 再 `DELETE p`，界面摘要分别为 `deleted 0 vertices, deleted 1 edges.` 与 `deleted 1 vertices, deleted 0 edges.`，清理后计数恢复。 |
| 聚合时同名/重复关系会不会重复计数 | 使用 `count(DISTINCT m)`，按去重电影计数。当前 CSV 的 60 个 `(person.id, movie.id)` 对无重复，去重口径更稳健。此外 Top 10 存在大量计数并列，报告说明了排序截断规则。 |

### 6.2 实验总结

本次用老师提供的三份 CSV 完成了 `person —produce→ movie` 属性图的建模、导入、CRUD 和聚合查询。与关系表相比，图模型把“谁制作了哪部电影”直接存成边，因此从人物找到电影只需一条模式匹配；分组统计制片人作品数也只需要沿 `produce` 边匹配后 `count(DISTINCT m)`。同时，数据核对表明 60 条制作关系只覆盖 665 位人物中的 45 位、54 部电影中的 36 部，聚合结果必须结合数据覆盖范围解释。

### 6.3 复现材料

| 路径 | 内容 |
|---|---|
| `data/` | 老师三份 CSV 的 UTF-8 规范导入副本与数据说明 |
| `queries/` | 计数核验、关系查询、完整 CRUD、两个聚合查询的 Cypher 脚本 |
| `deploy/` | Docker 安装、TuGraph 镜像加载、容器启动、SSH 隧道脚本（真实地址/密钥未入库） |
| `scripts/prepare_teacher_data.py` | 数据清洗、ID/端点完整性检查并生成统计清单 |
| `scripts/export_images.py` | 原始截图裁剪为报告图片 |
| `scripts/build_report_docx.py` | 由 README.md 生成排版后的 Word 报告 |
| `artifacts/dataset_validation.json` | 数据计数、分布、SHA-256 |
| `artifacts/runtime_verification.txt` | TuGraph 实际运行结果汇总（导入、计数、CRUD、聚合） |
| `artifacts/deployment_check.txt` | ECS 环境、Docker 与 TuGraph 启动日志核验（已脱敏） |
| `docs/images/` | 报告使用的 21 张公开脱敏截图 |
| `report.docx` / `report.pdf` | 可直接下载查看的 Word / PDF 报告 |

公开仓库地址：<https://github.com/guobingyin/tugraph-homework-1>
