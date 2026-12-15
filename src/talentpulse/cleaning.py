"""Reusable cleaning steps for TalentPulse."""
from pathlib import Path
import pandas as pd

ROLE_PATTERNS = {
    "Data Analyst": r"\bdata\s+analyst\b",
    "BI Analyst/Developer": r"\b(?:power\s*bi|tableau|bi|business intelligence)\s+(?:analyst|developer|engineer)\b|^\s*power\s*bi\s*$",
    "Data Scientist": r"\bdata\s+scientist\b",
    "ML Engineer": r"\b(?:machine learning|ml|ai\s*/\s*ml|ai\s*ml)\s+engineer\b|\bml\s*ops\s+engineer\b|\bengineer\s*-\s*ml\s*ops\b",
    "Data Engineer": r"\bdata\s+(?:platform\s+)?engineer(?:s|ing)?\b|\bbig\s+data\s+(?:developer|engineer)\b",
}
OTHER = "Other/Unclassified"


def load_raw(raw_dir):
    """Load and stack both Naukri files without changing their values."""
    frames = []
    for source in ["data_scientist", "software_engineer"]:
        path = Path(raw_dir) / f"naukri_{source}.jsonl"
        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")
        df = pd.read_json(path, lines=True, dtype=False)
        df["source_file"] = source
        frames.append(df)
    return pd.concat(frames, ignore_index=True)


def normalise_text(series):
    """Lowercase and strip HTML and extra spaces, for comparison only."""
    return (series.fillna("").astype(str).str.lower()
            .str.replace(r"<[^>]+>", " ", regex=True)
            .str.replace(r"\s+", " ", regex=True)
            .str.strip())


def remove_duplicates(df):
    """Remove repeated IDs, then repeated content. Return data and a log."""
    by_id = df.drop_duplicates(subset="jobId", keep="first")

    cols = ["title", "companyName", "location", "jobDescription"]
    key = pd.DataFrame({c: normalise_text(by_id[c]) for c in cols})
    unique = by_id.loc[~key.duplicated()].copy()

    log = pd.DataFrame(
        [("Repeated jobId", len(df), len(df) - len(by_id), len(by_id)),
         ("Same title, company, location, description",
          len(by_id), len(by_id) - len(unique), len(unique))],
        columns=["reason", "rows_before", "rows_removed", "rows_after"],
    )
    return unique, log


def assign_role(df):
    """A title matching exactly one pattern gets that role; else OTHER."""
    title = df["title"].fillna("").str.lower()
    matches = pd.DataFrame({role: title.str.contains(pattern, regex=True)
                            for role, pattern in ROLE_PATTERNS.items()})
    return matches.idxmax(axis=1).where(matches.sum(axis=1) == 1, OTHER)

def add_experience(df):
    """Split text such as '2-5 Yrs' into numbers and a level."""
    df = df.copy()
    parts = (df["experience"].fillna("").astype(str)
             .str.extract(r"^\s*(\d+)\s*(?:-\s*(\d+))?\s*Yrs?\s*$")
             .apply(pd.to_numeric, errors="coerce"))
    df["min_experience"] = parts[0]
    df["max_experience"] = parts[1].fillna(parts[0])
    # Level by minimum years: Entry 0-1, Mid 2-5, Senior 6+
    level = pd.cut(df["min_experience"], bins=[-1, 1, 5, 100],
                   labels=["Entry", "Mid", "Senior"])
    df["experience_category"] = level.astype(object).fillna("Not stated")
    return df

def _to_lpa(number, unit):
    """Convert to lakhs per year. Comma numbers such as 50,000 are rupees."""
    in_rupees = number.str.contains(",", na=False)
    value = pd.to_numeric(number.str.replace(",", ""), errors="coerce")
    value = value.where(in_rupees | unit.notna())   # no unit, no guess
    value = value.mask(in_rupees, value / 100_000)
    return value.mask((unit == "cr") & ~in_rupees, value * 100)


def add_salary(df):
    """Parse annual and monthly pay. Undisclosed values stay missing."""
    df = df.copy()
    text = df["salary"].fillna("").astype(str).str.strip().str.lower()

    # Annual pay: a single value or a range
    parts = text.str.extract(
        r"^([\d.,]+)\s*(lacs?|cr)?\s*(?:-\s*([\d.,]+)\s*(lacs?|cr)?)?\s*pa\b")
    df["salary_min_lpa"] = _to_lpa(parts[0], parts[1].fillna(parts[3]))
    df["salary_max_lpa"] = _to_lpa(parts[2].fillna(parts[0]),
                                   parts[3].fillna(parts[1]))
    df["salary_midpoint_lpa"] = (df["salary_min_lpa"] + df["salary_max_lpa"]) / 2

    # Monthly pay, kept separate from annual salary
    month = (text.str.extract(r"^([\d,]+)\s*(?:-\s*([\d,]+))?\s*/\s*month")
             .apply(lambda s: pd.to_numeric(s.str.replace(",", ""), errors="coerce")))
    df["monthly_pay_inr"] = (month[0] + month[1].fillna(month[0])) / 2

    status = pd.Series("Unparsed", index=df.index)
    status = status.mask(text == "not disclosed", "Not disclosed")
    status = status.mask(text == "unpaid", "Unpaid")
    status = status.mask(df["salary_midpoint_lpa"].notna(), "Stated")
    status = status.mask(df["monthly_pay_inr"].notna(), "Monthly")
    status = status.mask(text.str.match(r"^0\s*pa\b"), "Zero")
    df["salary_status"] = status
    df["salary_disclosed"] = status == "Stated"   # annual salary only
    df["is_internship"] = df["title"].fillna("").str.lower().str.contains(
        r"\bintern(?:ship)?\b", regex=True)
    return df
    
def add_salary_flags(df):
    """Mark salaries to leave out of comparisons. No rows are removed."""
    df = df.copy()
    title = df["title"].fillna("").str.lower()

    # Under 3 LPA while asking for 3+ years: likely an entry error
    df["salary_suspect"] = ((df["salary_midpoint_lpa"] < 3)
                            & (df["min_experience"] >= 3))
    df["onsite_abroad"] = title.str.contains(
        r"on\s*-?\s*site[\s:\-]*(?:for |in |at )?(?:usa|us|uk|europe|uae|dubai|singapore)\b",
        regex=True)
    df["salary_usable"] = (df["salary_disclosed"] & ~df["salary_suspect"]
                           & ~df["onsite_abroad"] & ~df["is_internship"])
    return df

import re

CITY_ALIASES = {
    "bangalore": "Bengaluru", "bengaluru": "Bengaluru",
    "bangalore rural": "Bengaluru", "gurgaon": "Gurgaon", "gurugram": "Gurgaon",
    "new delhi": "Delhi", "delhi": "Delhi", "bombay": "Mumbai",
    "calcutta": "Kolkata", "trivandrum": "Thiruvananthapuram", "cochin": "Kochi",
    "delhi ncr": "Delhi NCR", "ncr": "Delhi NCR", "mumbai suburbs": "Mumbai",
}
NCR = {"Delhi", "Gurgaon", "Noida", "Greater Noida", "Faridabad",
       "Ghaziabad", "Delhi NCR"}


def split_cities(location):
    """Turn a location string into a list of standard city names."""
    text = str(location).lower()
    text = re.sub(r"\([^)]*\)", "", text)                 # drop (areas)
    text = re.sub(r"^\s*(?:hybrid|remote|temp\.?\s*wfh)\b\s*-?\s*", "", text)
    text = re.sub(r"delhi\s*/\s*ncr", "delhi ncr", text)
    cities = []
    for part in re.split(r"[,/]", text):
        part = part.strip(" .-")
        if part in ("", "remote", "nan", "none", "india"):
            continue
        city = CITY_ALIASES.get(part, part.title())
        if city not in cities:
            cities.append(city)
    return cities


def add_location(df):
    df = df.copy()
    loc = df["location"].fillna("").astype(str).str.lower()
    mode = pd.Series("Not stated", index=df.index)
    mode = mode.mask(loc.str.contains(r"remote|wfh|work from home", regex=True), "Remote")
    df["work_mode"] = mode.mask(loc.str.contains("hybrid"), "Hybrid")
    df["cities"] = df["location"].fillna("").map(split_cities)
    df["city_count"] = df["cities"].str.len()
    df["in_delhi_ncr"] = df["cities"].map(lambda c: bool(NCR.intersection(c)))
    return df


def job_city_table(df):
    """One row per job and city, so multi-city jobs count under each."""
    table = df[["jobId", "role_family", "cities"]].explode("cities")
    return table.dropna(subset=["cities"]).rename(columns={"cities": "city"})

import html


def add_text_and_dates(df):
    """Clean descriptions, dates, titles and company names."""
    df = df.copy()
    df["description_clean"] = (df["jobDescription"].fillna("").astype(str)
                               .map(html.unescape)
                               .str.replace(r"<[^>]+>", " ", regex=True)
                               .str.replace(r"\s+", " ", regex=True).str.strip())
    df["job_description_length"] = df["description_clean"].str.split().str.len()
    df["short_description"] = df["job_description_length"] < 30

    date = pd.to_datetime(df["createdDate"], format="ISO8601", errors="coerce")
    df["posted_date"] = date.where(date.dt.year > 1970).dt.date

    df["title_clean"] = df["title"].fillna("").str.replace(r"\s+", " ", regex=True).str.strip()
    df["company_name"] = df["companyName"].fillna("").str.replace(r"\s+", " ", regex=True).str.strip()
    # Key for grouping variants such as "Pvt Ltd" and "Private Limited"
    df["company_key"] = (df["company_name"].str.lower()
                         .str.replace(r"\b(?:private|pvt|limited|ltd|llp|inc)\b", " ", regex=True)
                         .str.replace(r"[^\w&]+", " ", regex=True).str.strip())
    return df