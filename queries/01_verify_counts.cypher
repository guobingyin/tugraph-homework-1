// 图项目：movie_graph；以下三条在 TuGraph Browser 中分别执行。
MATCH (p:person) RETURN count(p) AS person_count;
MATCH (m:movie) RETURN count(m) AS movie_count;
MATCH ()-[r:produce]->() RETURN count(r) AS produce_count;
