USE talentpulse;

-- 5. Top 5 skills in each role (CTE + DENSE_RANK)
WITH role_skill AS (
    SELECT j.role_family, s.skill_name, COUNT(*) AS jobs
    FROM jobs AS j
    JOIN job_skills AS js ON js.job_id = j.job_id
    JOIN skills AS s ON s.skill_id = js.skill_id
    GROUP BY j.role_family, s.skill_name
),
ranked AS (
    SELECT role_family, skill_name, jobs,
           DENSE_RANK() OVER (PARTITION BY role_family ORDER BY jobs DESC) AS skill_rank
    FROM role_skill
)
SELECT role_family, skill_rank, skill_name, jobs
FROM ranked
WHERE skill_rank <= 5
ORDER BY role_family, skill_rank;

-- 6. Median stated salary by role, in LPA (ROW_NUMBER)
WITH ordered AS (
    SELECT role_family, salary_midpoint,
           ROW_NUMBER() OVER (PARTITION BY role_family ORDER BY salary_midpoint) AS rn,
           COUNT(*)     OVER (PARTITION BY role_family) AS n
    FROM jobs
    WHERE salary_usable = 1
)
SELECT role_family, n AS jobs_with_salary,
       ROUND(AVG(salary_midpoint), 1) AS median_lpa
FROM ordered
WHERE rn IN (FLOOR((n + 1) / 2.0), FLOOR((n + 2) / 2.0))
GROUP BY role_family, n
ORDER BY median_lpa DESC;

-- 7. Skill gap: what Data Scientist postings mention more than Data Analyst postings
WITH totals AS (
    SELECT SUM(role_family = 'Data Analyst')   AS analysts,
           SUM(role_family = 'Data Scientist') AS scientists
    FROM jobs
),
mentions AS (
    SELECT s.skill_name,
           SUM(j.role_family = 'Data Analyst')   AS analyst_jobs,
           SUM(j.role_family = 'Data Scientist') AS scientist_jobs
    FROM jobs AS j
    JOIN job_skills AS js ON js.job_id = j.job_id
    JOIN skills AS s ON s.skill_id = js.skill_id
    GROUP BY s.skill_name
)
SELECT m.skill_name,
       ROUND(100.0 * m.analyst_jobs / t.analysts, 1)     AS analyst_pct,
       ROUND(100.0 * m.scientist_jobs / t.scientists, 1) AS scientist_pct,
       ROUND(100.0 * m.scientist_jobs / t.scientists
           - 100.0 * m.analyst_jobs / t.analysts, 1)     AS gap_points
FROM mentions AS m
CROSS JOIN totals AS t
ORDER BY gap_points DESC
LIMIT 10;

-- 8. Skills that appear together most often (self join)
SELECT a.skill_name AS skill_1, b.skill_name AS skill_2, COUNT(*) AS jobs
FROM job_skills AS x
JOIN job_skills AS y ON y.job_id = x.job_id AND y.skill_id > x.skill_id
JOIN skills AS a ON a.skill_id = x.skill_id
JOIN skills AS b ON b.skill_id = y.skill_id
GROUP BY a.skill_name, b.skill_name
ORDER BY jobs DESC
LIMIT 10;

-- 9. Experience mix by role (conditional aggregation)
SELECT role_family,
       ROUND(100.0 * SUM(experience_category = 'Entry')  / COUNT(*), 1) AS entry_pct,
       ROUND(100.0 * SUM(experience_category = 'Mid')    / COUNT(*), 1) AS mid_pct,
       ROUND(100.0 * SUM(experience_category = 'Senior') / COUNT(*), 1) AS senior_pct
FROM jobs
GROUP BY role_family
ORDER BY entry_pct DESC;

-- 10. Top 3 cities for each role
WITH role_city AS (
    SELECT j.role_family, c.city, COUNT(*) AS jobs
    FROM jobs AS j
    JOIN job_cities AS c ON c.job_id = j.job_id
    GROUP BY j.role_family, c.city
),
ranked AS (
    SELECT role_family, city, jobs,
           ROW_NUMBER() OVER (PARTITION BY role_family ORDER BY jobs DESC, city) AS city_rank
    FROM role_city
)
SELECT role_family, city_rank, city, jobs
FROM ranked
WHERE city_rank <= 3
ORDER BY role_family, city_rank;
