"""Dictionary-based skill extraction for TalentPulse."""
import re
import pandas as pd

# category -> {skill name: regex of accepted spellings (lowercase)}
SKILLS = {
    "Programming": {
        "Python": r"python", "SQL": r"sql|pl ?/? ?sql", "Scala": r"scala",
        "Java": r"java", "C++": r"c\+\+", "R": None,
        "JavaScript": r"javascript", "Shell Scripting": r"shell script(?:s|ing)?|bash(?: script(?:s|ing)?)?",
    },
    "BI and Visualisation": {
        "Power BI": r"power ?bi", "Tableau": r"tableau", "Excel": None,
        "Qlik": r"qlik(?: ?view| ?sense)?", "Looker": r"looker", "DAX": r"dax",
        "SSRS": r"ssrs", "Data Visualization": r"(?:data )?visuali[sz]ations?",
    },
    "Statistics": {
        "Statistics": r"statistics|statistical (?:analysis|model(?:l)?ing|tools|methods|techniques)|hypothesis testing",
        "SAS": r"sas", "Predictive Modeling": r"predictive model(?:s|(?:l)?ing)?",
        "Forecasting": r"forecast(?:s|ing)?", "Logistic Regression": r"logistic regression",
        "Time Series": r"time[ -]series", "A/B Testing": r"a/b test(?:ing)?",
    },
    "Machine Learning": {
        "Machine Learning": r"machine learning|ml",
        "Deep Learning": r"deep learning", "NLP": r"nlp|natural language processing",
        "Computer Vision": r"computer vision", "Neural Networks": r"neural networks?",
        "Artificial Intelligence": r"artificial intelligence|ai", "MLOps": r"ml ?ops|ml operations",
    },
    "Generative AI": {
        "Generative AI": r"gen(?:erative)?[ -]?ai", "LLMs": r"llms?(?: ?ops)?|large language models?",
        "RAG": r"rag|retrieval[ -]augmented generation", "LangChain": r"lang ?chain",
    },
    "Data Science Libraries": {
        "Pandas": r"pandas", "NumPy": r"numpy", "Scikit-learn": r"scikit[ -]?learn|sklearn",
        "TensorFlow": r"tensor ?flow", "PyTorch": r"py ?torch", "Keras": r"keras",
        "XGBoost": r"xgboost",
    },
    "Databases and Warehouses": {
        "MySQL": r"my ?sql", "PostgreSQL": r"postgres(?:ql)?", "Oracle": r"oracle",
        "SQL Server": r"sql server|ms ?sql", "MongoDB": r"mongo ?db", "NoSQL": r"no ?sql",
        "Cassandra": r"cassandra", "Snowflake": r"snowflake", "BigQuery": r"big ?query",
        "Redshift": r"redshift", "Teradata": r"teradata",
    },
    "Data Engineering": {
        "Apache Spark": r"(?:py)?spark", "Hadoop": r"hadoop", "Hive": r"hive",
        "Kafka": r"kafka", "Airflow": r"airflow", "Databricks": r"data ?bricks",
        "ETL": r"etl", "Data Warehousing": r"data ?warehous(?:e|ing)",
        "Data Modeling": r"data model(?:s|(?:l)?ing)", "Data Lake": r"data ?lake",
        "Informatica": r"informatica", "SSIS": r"ssis", "dbt": r"dbt",
        "Data Quality": r"data quality", "Data Governance": r"data governance",
    },
    "Cloud": {
        "AWS": r"aws|amazon web services", "Azure": r"azure",
        "Google Cloud": r"gcp|google cloud", "Azure Data Factory": r"azure data factory|adf",
        "Azure Synapse": r"synapse", "AWS Glue": None,
    },
    "DevOps and Practices": {
        "Git": r"git|github|gitlab", "Docker": r"docker", "Kubernetes": r"kubernetes|k8s",
        "CI/CD": r"ci ?/ ?cd|continuous integration", "Linux": r"linux|unix",
        "Agile": r"agile|scrum",
    },
}


def _word(pattern):
    """Match whole words only, so 'java' does not match 'javascript'."""
    return rf"(?<![\w+#])(?:{pattern})(?![\w+#])"


def _tag(pattern):
    """Match one complete tag in a comma-separated list."""
    return rf"(?:^|,)\s*(?:{pattern})\s*(?=,|$)"


# Ambiguous terms: (rule for tags, stricter rule for descriptions)
SPECIAL = {
    "R": (_tag(r"r|r programming"),
          r"\br (?:programming|language|studio)\b|\brstudio\b"
          r"|\b(?:python|sas)\s*(?:,|/|\bor\b|\band\b)\s*r\b(?![&\-'])"
          r"|(?<![\w&.\-'])r\s*(?:,|/|\bor\b|\band\b)\s*(?:python|sas)\b"),
    "Excel": (_tag(r"(?:ms |microsoft |advanced? )?excel"),
              r"\b(?:ms|microsoft|advanced?)[ -]excel\b"
              r"|\bexcel (?:skills?|sheets?|macros?)\b|\bexcel(?=\s*[,/)])"),
    "AWS Glue": (_tag(r"(?:aws )?glue"), r"\baws glue\b"),
}


def skill_table():
    rows = [(name, category) for category, group in SKILLS.items() for name in group]
    table = pd.DataFrame(rows, columns=["skill_name", "skill_family"])
    table.insert(0, "skill_id", range(1, len(table) + 1))
    return table


def extract_skills(jobs):
    """One row per job and skill, noting where the skill was found."""
    tags = jobs["tagsAndSkills"].fillna("").str.lower()
    text = jobs["description_clean"].fillna("").str.lower()
    found = []
    for group in SKILLS.values():
        for name, pattern in group.items():
            tag_rule, text_rule = SPECIAL.get(name) or (_word(pattern), _word(pattern))
            in_tags = tags.str.contains(tag_rule, regex=True)
            in_text = text.str.contains(text_rule, regex=True)
            hit = in_tags | in_text
            found.append(pd.DataFrame({
                "jobId": jobs.loc[hit, "jobId"], "skill_name": name,
                "in_tags": in_tags[hit], "in_description": in_text[hit]}))
    return pd.concat(found, ignore_index=True)
