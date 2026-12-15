USE talentpulse;

-- 1. Did everything load?
SELECT (SELECT COUNT(*) FROM jobs)       AS jobs,
       (SELECT COUNT(*) FROM skills)     AS skills,
       (SELECT COUNT(*) FROM job_skills) AS job_skills,
       (SELECT COUNT(*) FROM job_cities) AS job_cities;

-- 2. Jobs by role, with each role's share
SELECT role_family,
       COUNT(*) AS jobs,
       ROUND(100 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS pct
FROM jobs
GROUP BY role_family
ORDER BY jobs DESC;

-- 3. Top 10 skills (JOIN)
SELECT s.skill_name,
       COUNT(*) AS jobs,
       ROUND(100 * COUNT(*) / (SELECT COUNT(*) FROM jobs), 1) AS pct_of_jobs
FROM job_skills AS js
JOIN skills AS s ON s.skill_id = js.skill_id
GROUP BY s.skill_name
ORDER BY jobs DESC
LIMIT 10;

-- 4. Top 10 cities
SELECT city, COUNT(*) AS jobs
FROM job_cities
GROUP BY city
ORDER BY jobs DESC
LIMIT 10;