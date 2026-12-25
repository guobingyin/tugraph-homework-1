// 扩展聚合：按电影分级 rated 分组，统计影片数量和平均时长（分钟）。
MATCH (m:movie)
RETURN m.rated AS rated, count(m) AS movie_count, avg(m.duration) AS avg_duration
ORDER BY movie_count DESC;
