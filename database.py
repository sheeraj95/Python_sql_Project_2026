import os
import pandas as pd
from sqlalchemy import create_engine, text

# --- Confrigur your workbench credentials ---
db_user ="root"
db_password = "Admin"
db_host = "localhost"
db_port = "3306"
db_name = "campus_db"
csv_path = "C:\Lectures 2025-26\Python Sql Project 13-09-2026\indian_engineering_placement_2026.csv"

default_database_url = f"mysql+pymysql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
database_url = f"{default_database_url}/{db_name}"
engine = create_engine(database_url)


def ensure_database()-> None:

    """Create the target database if it does not exit"""

    default_engine = create_engine(default_database_url)
    with default_engine.connect() as conn:
        conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {db_name}"))
        conn.dispose()


        global engine
        engine = create_engine(database_url)



def init_db(csv_path: str = csv_path):

    """ Cleans raw data, inouts nulls and streams into Mysql """

    if not os.path.exists(csv_path):
        raise FileNotFoundError(f"source file '{csv_path}' was not found")

    ensure_database()

    df = pd.read_csv(csv_path)

    # Impute missing values with meadians
    if "open_source_contribution" in df.columns:
        df["open_source_contribution"] = df["open_source_contribution"].fillna(
            df["open_source_contribution"].median()

        )

    if "linkedin_Activity_score" in df.columns:
        df["linkedin_Activity_score"] = df["linkedin_Activity_score"].fillna(
            df["linkedin_Activity_score"].median()
        )

    # Stream data into Mysql

    df.to_sql("students", con=engine, if_exists="replace", index=False)

    # create indexes in mysql a safe profix length for string columns

    with engine.connect() as conn:
        conn.execute(text("alter table students add index idx_tier (college_tier(50));"))
        conn.execute(text("alter table students add index idx_branch (branch(50));"))
        conn.execute(text("alter table students add index idx_college_placement (placement_status(20));"))
        conn.execute(text("alter table students add index idx_college_cgpa (cgpa);"))
        conn.execute(text("alter table students add index idx_DSA (dsa_Problem_solved);"))
        conn.commit()

    print("Data successfully loaded and indexes created in MySQL workbench")


def run_query(query: str, params: tuple = ()) -> pd.DataFrame:
    """
    Runs queries against MySQL using SQLAlchemy.
    Supports both positional tuple params and plain SQL strings.
    """
    with engine.connect() as conn:
        if not params:
            return pd.read_sql_query(text(query), conn)

        if isinstance(params, dict):
            return pd.read_sql_query(text(query), conn, params=params)

        sql = query
        named_params = {}
        for index, value in enumerate(params, start=1):
            sql = sql.replace("?", f":p{index}", 1)
            named_params[f"p{index}"] = value

        return pd.read_sql_query(text(sql), conn, params=named_params)


if __name__ == "__main__":
    init_db()
    