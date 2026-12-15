"""Load the cleaned TalentPulse CSVs into the MySQL database `talentpulse`.

Run sql/01_schema.sql first. Safe to rerun: the tables are emptied and refilled.
"""
from getpass import getpass
from pathlib import Path

import mysql.connector
import pandas as pd

DATA = Path(__file__).resolve().parents[2] / "data" / "processed"


def read(name):
    return pd.read_csv(DATA / name, dtype={"jobId": str}, encoding="utf-8")


def prepare():
    """Return one DataFrame per table, with columns named as in the schema."""
    core = read("jobs_core.csv")
    skills = read("skills.csv")[["skill_id", "skill_name", "skill_family"]]

    jobs = core.rename(columns={
        "jobId": "job_id", "title_clean": "title", "company_name": "company",
        "salary_min_lpa": "salary_min", "salary_max_lpa": "salary_max",
        "salary_midpoint_lpa": "salary_midpoint", "description_clean": "description"})
    jobs["posted_date"] = pd.to_datetime(
        jobs["posted_date"], errors="coerce", format="mixed").dt.date
    jobs["salary_usable"] = jobs["salary_usable"].astype(int)
    jobs = jobs[["job_id", "title", "company", "role_family", "work_mode",
                 "posted_date", "experience_category", "min_experience",
                 "max_experience", "salary_min", "salary_max", "salary_midpoint",
                 "salary_usable", "description"]]

    found = read("job_skills.csv")
    job_skills = found.merge(skills, on="skill_name", how="left")
    if job_skills["skill_id"].isna().any():
        raise ValueError("job_skills.csv has a skill that is not in skills.csv")
    job_skills = job_skills.rename(columns={"jobId": "job_id"})
    job_skills = job_skills[["job_id", "skill_id"]].astype({"skill_id": int})
    job_skills = job_skills.drop_duplicates()

    cities = core[["jobId", "cities"]].dropna()
    cities = cities.assign(city=cities["cities"].str.split("|")).explode("city")
    cities["city"] = cities["city"].str.strip()
    job_cities = cities[cities["city"] != ""].rename(columns={"jobId": "job_id"})
    job_cities = job_cities[["job_id", "city"]].drop_duplicates()

    # Order matters: parent tables first
    return {"jobs": jobs, "skills": skills,
            "job_skills": job_skills, "job_cities": job_cities}


def rows(frame):
    """Plain Python values, with missing values as None (SQL NULL)."""
    return frame.astype(object).where(frame.notna(), None).values.tolist()


def main():
    tables = prepare()
    connection = mysql.connector.connect(
        host="127.0.0.1", port=3306, user="root", database="talentpulse",
        password=getpass("MySQL root password (nothing shows as you type): "),
        charset="utf8mb4")
    cursor = connection.cursor()

    for name in reversed(list(tables)):
        cursor.execute(f"DELETE FROM {name}")

    for name, frame in tables.items():
        columns = ", ".join(frame.columns)
        marks = ", ".join(["%s"] * len(frame.columns))
        sql = f"INSERT INTO {name} ({columns}) VALUES ({marks})"
        data = rows(frame)
        for start in range(0, len(data), 500):
            cursor.executemany(sql, data[start:start + 500])

    connection.commit()  # nothing is saved if an error happens before this

    for name, frame in tables.items():
        cursor.execute(f"SELECT COUNT(*) FROM {name}")
        print(f"{name:<11} in MySQL: {cursor.fetchone()[0]:>6}   expected: {len(frame):>6}")

    cursor.close()
    connection.close()


if __name__ == "__main__":
    main()
