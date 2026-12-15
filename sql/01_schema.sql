CREATE DATABASE IF NOT EXISTS talentpulse
  CHARACTER SET utf8mb4;
USE talentpulse;

-- Safe to rerun: drops only TalentPulse tables
DROP TABLE IF EXISTS job_skills;
DROP TABLE IF EXISTS job_cities;
DROP TABLE IF EXISTS skills;
DROP TABLE IF EXISTS jobs;

CREATE TABLE jobs (
    job_id              VARCHAR(30)  PRIMARY KEY,
    title               VARCHAR(500),
    company             VARCHAR(300),
    role_family         VARCHAR(40)  NOT NULL,
    work_mode           VARCHAR(20)  NOT NULL,
    posted_date         DATE,
    experience_category VARCHAR(20)  NOT NULL,
    min_experience      SMALLINT,
    max_experience      SMALLINT,
    salary_min          DECIMAL(10,2),
    salary_max          DECIMAL(10,2),
    salary_midpoint     DECIMAL(10,2),
    salary_usable       BOOLEAN      NOT NULL,
    description         MEDIUMTEXT
);

CREATE TABLE skills (
    skill_id     INT          PRIMARY KEY,
    skill_name   VARCHAR(60)  NOT NULL UNIQUE,
    skill_family VARCHAR(60)  NOT NULL
);

CREATE TABLE job_skills (
    job_id   VARCHAR(30) NOT NULL,
    skill_id INT         NOT NULL,
    PRIMARY KEY (job_id, skill_id),
    FOREIGN KEY (job_id)   REFERENCES jobs(job_id),
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
);

CREATE TABLE job_cities (
    job_id VARCHAR(30)  NOT NULL,
    city   VARCHAR(100) NOT NULL,
    PRIMARY KEY (job_id, city),
    FOREIGN KEY (job_id) REFERENCES jobs(job_id)
);

SHOW TABLES;