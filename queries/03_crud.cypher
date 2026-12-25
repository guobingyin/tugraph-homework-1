// 测试数据使用 id=999901，与老师提供的 665 个 person 不冲突。
// 1. CREATE：新增测试人物点。
CREATE (p:person {id: 999901, name: 'Test Producer', born: 1990, poster_image: 'test_poster.jpg'})
RETURN p.id AS id, p.name AS name, p.born AS born;

// 2. READ：按主键查询测试人物。
MATCH (p:person {id: 999901})
RETURN p.id AS id, p.name AS name, p.born AS born, p.poster_image AS poster;

// 3. CREATE 关系：让测试人物制作电影 The Matrix（movie.id=1）。
MATCH (p:person {id: 999901}), (m:movie {id: 1})
CREATE (p)-[r:produce]->(m)
RETURN p.name AS producer, type(r) AS relation, m.title AS movie;

// 4. UPDATE：修改测试人物的姓名与出生年。
MATCH (p:person {id: 999901})
SET p.name = 'Test Producer Updated', p.born = 1991
RETURN p.id AS id, p.name AS name, p.born AS born;

// 5. READ：经 produce 关系读回修改后的姓名与电影标题。
MATCH (p:person {id: 999901})-[r:produce]->(m:movie)
RETURN p.name AS producer, type(r) AS relation, m.title AS movie;

// 6. DELETE 关系：删除测试人物与 The Matrix 之间的 produce。
MATCH (p:person {id: 999901})-[r:produce]->(m:movie {id: 1})
DELETE r;

// 7. DELETE 点：删除测试人物。
MATCH (p:person {id: 999901})
DELETE p;

// 8. 清理后核验：测试点应为 0，person 应恢复为 665，produce 应恢复为 60。
MATCH (p:person {id: 999901}) RETURN count(p) AS remaining_test_person;
MATCH (p:person) RETURN count(p) AS person_count;
MATCH ()-[r:produce]->() RETURN count(r) AS produce_count;
