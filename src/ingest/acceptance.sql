-- Run only on the completed development cohort.
SELECT count(*) FROM creators;

SELECT count(*) FROM (
 SELECT creators.ch FROM creators LEFT JOIN posts USING(ch)
 GROUP BY creators.ch HAVING count(posts.id)<:minimum
);

SELECT count(*) FROM (
 SELECT creators.ch FROM creators LEFT JOIN posts USING(ch)
 GROUP BY creators.ch HAVING min(d) IS NULL OR
 max(d)<CASE WHEN substr(min(d),6)='02-29' THEN date(min(d),'+1 year','-1 day')
 ELSE date(min(d),'+1 year') END
);

SELECT count(DISTINCT band) FROM creators;

-- Run once per plan date. Exclude same-day posts before ranking.
WITH history AS (
 SELECT ch,d,title,tags,row_number() OVER(PARTITION BY ch ORDER BY d DESC,id) AS rn
 FROM posts WHERE d<:plan
), stats AS (
 SELECT ch,count(*) AS n,sum(d>=date(:plan,:window)) AS active,
 sum(on_topic(title,tags)) AS relevant,sum(avoid_content(title,tags)) AS avoided
 FROM history WHERE rn<=:history GROUP BY ch
)
SELECT count(*) FROM stats WHERE active>=:activity AND relevant>=:fit*n AND avoided<=:avoid*n;
