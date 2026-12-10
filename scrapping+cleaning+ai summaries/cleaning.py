import re
import csv
import pandas as pd
from urllib.parse import urlparse

# ===================== SETTINGS =====================

INPUT_FILE = "articles.csv"
OUTPUT_FILE = "articles_clean.csv"
REPORT_FILE = "cleaning_report.txt"

MIN_SUMMARY_CHARS = 20
DROP_EMPTY_SUMMARY = True

FILL_AUTHOR = "Unknown"
FILL_CATEGORY = "Uncategorized"

DROP_TC_VIDEO = False

# Only these 3 sources are allowed
ALLOWED_SOURCES = [
    "TechCrunch",
    "9to5Mac",
    "9to5Google"
]

# ====================================================

report = []


def log(text=""):
    print(text)
    report.append(str(text))


# ===================== TEXT CLEANING =====================

def clean_text(text):

    if pd.isna(text):
        return ""

    text = str(text)

    text = re.sub(r"<[^>]+>", " ", text)

    text = text.replace("\xa0", " ")

    text = re.sub(
        r"&(amp|nbsp|quot|#8217|#8216|#8220|#8221|#8211|#8212|#8230);",
        " ",
        text
    )

    text = re.sub(r"\s+", " ", text).strip()

    return text


# ===================== SUMMARY CLEANING =====================

def clean_summary(text):

    text = clean_text(text)

    text = re.sub(
        r"The post .*? appeared first on .*?$",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = re.sub(
        r"\[\s*(…|\.\.\.)\s*\]",
        "",
        text
    )

    text = re.sub(
        r"(Read more|Continue reading|Read the full story)\W*$",
        "",
        text,
        flags=re.IGNORECASE
    )

    return text.strip()


# ===================== SOURCE CLEANING =====================

def clean_source(text):

    text = clean_text(text)

    # Remove Page numbers
    text = re.sub(
        r"^Page\s+\d+\s*\|\s*",
        "",
        text,
        flags=re.IGNORECASE
    )

    text = text.strip()

    # Standardize source names
    source_lower = text.lower()

    source_mapping = {
        "techcrunch": "TechCrunch",
        "9to5mac": "9to5Mac",
        "9to5google": "9to5Google"
    }

    return source_mapping.get(source_lower, text)


# ===================== DOMAIN EXTRACTION =====================

def get_domain(link):

    try:
        return urlparse(link).netloc.replace("www.", "")

    except Exception:
        return ""


# ===================== MAIN CLEANING =====================

def main():

    # ---------- 1. LOAD DATA ----------

    df = pd.read_csv(
        INPUT_FILE,
        encoding="utf-8-sig",
        dtype=str,
        keep_default_na=False
    )

    start_rows = len(df)

    log("========== DATA CLEANING REPORT ==========")

    log(f"Rows at start: {start_rows}")

    log(f"Columns: {list(df.columns)}")


    # ---------- 2. EMPTY VALUES ----------

    df = df.replace(r"^\s*$", pd.NA, regex=True)

    log("\n--- Missing values BEFORE cleaning ---")

    for col in df.columns:

        log(f"{col:12s}: {int(df[col].isna().sum())}")


    # ---------- 3. CLEAN TEXT COLUMNS ----------

    df["title"] = df["title"].apply(clean_text)

    df["summary"] = df["summary"].apply(clean_summary)

    df["author"] = df["author"].apply(clean_text)

    df["categories"] = df["categories"].apply(clean_text)

    df["source"] = df["source"].apply(clean_source)

    df["link"] = df["link"].fillna("").astype(str).str.strip()


    # ---------- 4. KEEP ONLY 3 SOURCES ----------

    log("\n--- Source filtering ---")

    log("Allowed sources:")

    for source in ALLOWED_SOURCES:
        log(source)

    before = len(df)

    df = df[df["source"].isin(ALLOWED_SOURCES)].copy()

    removed_sources = before - len(df)

    log(f"Rows removed (unwanted sources): {removed_sources}")

    log(
        f"Unique sources after fixing names: "
        f"{df['source'].nunique()}"
    )


    # ---------- 5. REMOVE EMPTY TITLE / LINK ----------

    before = len(df)

    df = df[
        (df["title"] != "") &
        (df["link"] != "")
    ]

    log(
        f"\nRemoved (no title or no link): "
        f"{before - len(df)}"
    )


    # ---------- 6. REMOVE DUPLICATES ----------

    before = len(df)

    df = df.drop_duplicates(
        subset="link",
        keep="first"
    )

    log(f"Removed (same link): {before - len(df)}")


    before = len(df)

    df = df.drop_duplicates(
        subset=["title", "source"],
        keep="first"
    )

    log(
        f"Removed (same title + same source): "
        f"{before - len(df)}"
    )


    # ---------- 7. DATE CLEANING ----------

    try:

        df["published"] = pd.to_datetime(
            df["published"],
            errors="coerce",
            utc=True,
            format="mixed"
        )

        df["updated"] = pd.to_datetime(
            df["updated"],
            errors="coerce",
            utc=True,
            format="mixed"
        )

    except TypeError:

        df["published"] = pd.to_datetime(
            df["published"],
            errors="coerce",
            utc=True
        )

        df["updated"] = pd.to_datetime(
            df["updated"],
            errors="coerce",
            utc=True
        )


    # Remove missing or invalid published dates

    before = len(df)

    df = df[df["published"].notna()]

    log(
        f"Removed (published date missing or wrong): "
        f"{before - len(df)}"
    )


    # Fill missing updated dates

    df["updated"] = df["updated"].fillna(
        df["published"]
    )


    # Remove future dates

    now = pd.Timestamp.now(tz="UTC")

    before = len(df)

    df = df[df["published"] <= now]

    log(
        f"Removed (date in future): "
        f"{before - len(df)}"
    )


    # ---------- 8. SUMMARY CLEANING ----------

    short_summary = (
        df["summary"].str.len() < MIN_SUMMARY_CHARS
    )

    log(
        f"Rows with empty or very short summary: "
        f"{int(short_summary.sum())}"
    )

    if DROP_EMPTY_SUMMARY:

        df = df[~short_summary]

        log("  -> these rows were removed")


    # ---------- 9. FILL MISSING VALUES ----------

    log(
        f"Author missing (filled with '{FILL_AUTHOR}'): "
        f"{int((df['author'] == '').sum())}"
    )

    df.loc[
        df["author"] == "",
        "author"
    ] = FILL_AUTHOR


    df.loc[
        df["categories"] == "",
        "categories"
    ] = FILL_CATEGORY


    # ---------- 10. OPTIONAL TC VIDEO REMOVAL ----------

    if DROP_TC_VIDEO:

        before = len(df)

        df = df[df["author"] != "TC Video"]

        log(
            f"Removed (author is TC Video): "
            f"{before - len(df)}"
        )


    # ---------- 11. ADD HELPFUL COLUMNS ----------

    df["domain"] = df["link"].apply(get_domain)

    df["year"] = df["published"].dt.year

    df["month"] = df["published"].dt.month

    df["title_length"] = df["title"].str.len()

    df["summary_length"] = df["summary"].str.len()

    df["summary_words"] = (
        df["summary"].str.split().str.len()
    )


    # ---------- 12. SORT DATA ----------

    df = df.sort_values(
        "published",
        ascending=False
    ).reset_index(drop=True)


    # ---------- 13. FINAL COLUMNS ----------

    final_cols = [

        "title",
        "author",
        "published",
        "updated",
        "summary",
        "categories",
        "link",
        "guid",
        "source",
        "domain",
        "feed_url",
        "year",
        "month",
        "title_length",
        "summary_length",
        "summary_words"

    ]

    df = df[final_cols]


    # ---------- 14. SAVE CLEAN DATA ----------

    df.to_csv(
        OUTPUT_FILE,
        index=False,
        encoding="utf-8-sig",
        quoting=csv.QUOTE_NONNUMERIC
    )


    # ---------- 15. FINAL REPORT ----------

    log("\n========== AFTER CLEANING ==========")

    log(f"Rows at start : {start_rows}")

    log(f"Rows at end   : {len(df)}")

    log(f"Total removed : {start_rows - len(df)}")


    log(
        f"Date range    : {df['published'].min()} "
        f" to {df['published'].max()}"
    )


    # Articles per source

    log("\n--- Articles per source ---")

    log(
        df["source"].value_counts().to_string()
    )


    # Final source verification

    log("\n--- FINAL SOURCE VERIFICATION ---")

    log(
        f"Total unique sources: {df['source'].nunique()}"
    )

    log(
        f"Expected sources: {len(ALLOWED_SOURCES)}"
    )

    log(
        f"All required sources present: "
        f"{set(df['source'].unique()) == set(ALLOWED_SOURCES)}"
    )


    # Articles per year

    log("\n--- Articles per year ---")

    log(
        df["year"].value_counts()
        .sort_index()
        .to_string()
    )


    # Top authors

    log("\n--- Top 10 authors ---")

    log(
        df["author"].value_counts()
        .head(10)
        .to_string()
    )


    # Summary statistics

    log("\n--- Summary length (words) ---")

    log(
        df["summary_words"]
        .describe()
        .round(1)
        .to_string()
    )


    log(f"\nSaved clean data in: {OUTPUT_FILE}")


    # Save report

    with open(
        REPORT_FILE,
        "w",
        encoding="utf-8"
    ) as rf:

        rf.write("\n".join(report))


    log(f"Saved report in: {REPORT_FILE}")


# ===================== RUN =====================

if __name__ == "__main__":

    main()