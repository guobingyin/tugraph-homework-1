// 自设计聚合查询：按制片人分组，统计其参与制作的去重电影数量，取 Top 10。
MATCH (p:person)-[:produce]->(m:movie)
RETURN p.name AS producer, count(DISTINCT m) AS movie_count
ORDER BY movie_count DESC, producer ASC
LIMIT 10;
