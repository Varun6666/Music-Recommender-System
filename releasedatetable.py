import pandas as pd
from sqlalchemy import create_engine, text
import numpy as np

# Load the CSV (from your Spotify metadata)
df_tracks = pd.read_csv("sampled_playlist_metadata_with_dates.csv")

# Convert release_date column to datetime and extract year
df_tracks["release_date"] = pd.to_datetime(df_tracks["release_date"], errors="coerce")
df_tracks["release_year"] = df_tracks["release_date"].dt.year

# Calculate year_score: newer songs get higher weight
max_year = df_tracks["release_year"].max()
df_tracks["year_score"] = df_tracks["release_year"].apply(
    lambda y: 1 - (max_year - y) / 20 if pd.notnull(y) else np.nan
)

# Connect to PostgreSQL
engine = create_engine("postgresql://postgres:varun@localhost:5432/spotify")

# Update the DB
with engine.begin() as conn:
    for _, row in df_tracks.iterrows():
        if pd.isna(row["release_date"]):
            continue  # Skip rows with missing dates

        conn.execute(text("""
            UPDATE tracks
            SET release_date = :release_date,
                year_score = :year_score
            WHERE track_uri = :track_uri
        """), {
            "release_date": row["release_date"],
            "year_score": row["year_score"],
            "track_uri": row["track_uri"]
        })

print("Finished updating release dates and year scores.")