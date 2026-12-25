// 查询电影 The Matrix 的制作人员：从 person 沿 produce 关系走到 movie。
MATCH (p:person)-[:produce]->(m:movie {title: 'The Matrix'})
RETURN p.name AS producer, m.title AS movie;
