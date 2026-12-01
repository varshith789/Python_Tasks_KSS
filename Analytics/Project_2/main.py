# ======================================================================
#  PROJECT 2 : IGN GAME REVIEWS ANALYSIS
# ======================================================================

import os
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Show all columns when printing a DataFrame
pd.set_option("display.max_columns", None)
pd.set_option("display.width", 200)

# Create the "graphs" folder (if it does not exist) to store all images
os.makedirs("graphs", exist_ok=True)


# ======================================================================
# SCENARIO 1 : DATA LOADING & PREPROCESSING
# ======================================================================
print("\n========== SCENARIO 1: Loading & Preprocessing ==========")

# 1. Load the dataset
df = pd.read_csv("ign.csv")

# 2. First 5 rows, last 5 rows and shape (rows, columns)
print("\nFirst 5 rows:")
print(df.head())
print("\nLast 5 rows:")
print(df.tail())
print("\nShape of dataset:", df.shape)

# 3. Remove the unnecessary index column "Unnamed: 0"
df = df.drop(columns=["Unnamed: 0"], errors="ignore")

# 4. Check missing values in score, genre, platform
print("\nMissing values:")
print(df[["score", "genre", "platform"]].isnull().sum())

# 5. Handle missing values
#    - numeric column  "score" -> fill with the mean
#    - categorical     "genre" -> fill with the mode (most frequent value)
df["score"] = pd.to_numeric(df["score"], errors="coerce")
df["score"] = df["score"].fillna(df["score"].mean())
df["genre"] = df["genre"].fillna(df["genre"].mode()[0])

# 6. Make sure data types are correct
df["score"] = df["score"].astype(float)
for col in ["release_year", "release_month", "release_day"]:
    df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0).astype(int)

# Data-quality fix: one game has the impossible year 1970 (a default date).
# IGN started in 1996, so rows before 1996 are removed.
bad_rows = df["release_year"] < 1996
print("\nRows removed because of impossible release_year:", bad_rows.sum())
df = df[~bad_rows].reset_index(drop=True)

print("\nData types after cleaning:")
print(df.dtypes)


# ======================================================================
# SCENARIO 2 : LINE GRAPH (AVERAGE SCORE PER YEAR)
# ======================================================================
print("\n========== SCENARIO 2: Average score trend ==========")

# 1-2. Group by release_year and calculate the average score
yearly_avg = df.groupby("release_year")["score"].mean()

# 3. Convert the result into NumPy arrays
years = yearly_avg.index.to_numpy()
avg_scores = yearly_avg.to_numpy()

# 4-5. Plot the line graph with title and labels
plt.figure(figsize=(9, 5))
plt.plot(years, avg_scores, marker="o", color="blue")
plt.title("Average Game Score Over Years")
plt.xlabel("Release Year")
plt.ylabel("Average Score")
plt.grid(alpha=0.3)

# 6. Save the graph (save BEFORE show, otherwise the image is blank)
plt.savefig("graphs/avg_score_trend.png", dpi=150)
plt.show()


# ======================================================================
# SCENARIO 3 : FILTERING + BAR CHART (TOP PLATFORMS)
# ======================================================================
print("\n========== SCENARIO 3: Top platforms (score > 7) ==========")

# 1. Keep only games with score greater than 7
high_rated = df[df["score"] > 7]

# 2-3. Count high-rated games per platform and take the top 10
top_platforms = high_rated["platform"].value_counts().head(10)
print(top_platforms)

# 4. Convert to NumPy arrays
platform_names = top_platforms.index.to_numpy()
platform_counts = top_platforms.to_numpy()

# 5-6. Bar chart with rotated x-axis labels
plt.figure(figsize=(10, 5))
plt.bar(platform_names, platform_counts, color="purple")
plt.title("Top 10 Platforms by High-Rated Games (score > 7)")
plt.xlabel("Platform")
plt.ylabel("Count of Games")
plt.xticks(rotation=45, ha="right")
plt.tight_layout()                       # prevents labels from being cut off
plt.savefig("graphs/top_platforms_bar.png", dpi=150)
plt.show()


# ======================================================================
# SCENARIO 4 : PIE CHART (GENRE DISTRIBUTION)
# ======================================================================
print("\n========== SCENARIO 4: Genre distribution ==========")

# 1-2. Count games per genre and take the top 5
top_genres = df["genre"].value_counts().head(5)
print(top_genres)

# 3. Prepare labels and values
genre_labels = top_genres.index.to_numpy()
genre_values = top_genres.to_numpy()

# 4-5. Pie chart with percentage labels (autopct)
plt.figure(figsize=(7, 7))
plt.pie(genre_values, labels=genre_labels, autopct="%1.1f%%", startangle=90)
plt.title("Top 5 Game Genres")
plt.savefig("graphs/genre_distribution.png", dpi=150)
plt.show()


# ======================================================================
# SCENARIO 5 : ADVANCED ANALYSIS + MULTIPLE GRAPHS
# ======================================================================
print("\n========== SCENARIO 5: Advanced analysis ==========")

# ---------------- Part 1: Feature engineering ----------------
# score_category: >= 9 Excellent | 7 to <9 Good | < 7 Average
df["score_category"] = np.select(
    [df["score"] >= 9, (df["score"] >= 7) & (df["score"] < 9)],
    ["Excellent", "Good"],
    default="Average"
)
print("\nScore category counts:")
print(df["score_category"].value_counts())

# editors_choice: Y -> 1 , N -> 0
df["editors_choice"] = df["editors_choice"].map({"Y": 1, "N": 0})
df["editors_choice"] = df["editors_choice"].fillna(0).astype(int)

# ---------------- Part 2: NumPy analysis ----------------
# Yearly score growth = difference between consecutive yearly averages
yearly_scores = df.groupby("release_year")["score"].mean()
growth = np.diff(yearly_scores.to_numpy())      # one value fewer than years
growth_years = yearly_scores.index.to_numpy()[1:]

print("\nYearly score growth (change from previous year):")
for yr, g in zip(growth_years, growth):
    print(yr, ":", round(g, 3))

# ---------------- Part 3: Visualizations ----------------
# (a) Line graph: average score per release year
plt.figure(figsize=(9, 5))
plt.plot(yearly_scores.index.to_numpy(), yearly_scores.to_numpy(),
         marker="o", color="red")
plt.title("Average Score per Release Year")
plt.xlabel("Release Year")
plt.ylabel("Average Score")
plt.grid(alpha=0.3)
plt.savefig("graphs/score_trend.png", dpi=150)
plt.show()

# (b) Stacked bar chart: score_category count per release_year
category_counts = (df.groupby(["release_year", "score_category"])
                     .size()
                     .unstack(fill_value=0))
category_counts = category_counts[["Average", "Good", "Excellent"]]

category_counts.plot(kind="bar", stacked=True, figsize=(11, 5),
                     color=["orange", "royalblue", "green"])
plt.title("Score Category Count per Release Year")
plt.xlabel("Release Year")
plt.ylabel("Number of Games")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig("graphs/score_category_stacked.png", dpi=150)
plt.show()

# (c) Histogram: distribution of score
plt.figure(figsize=(9, 5))
plt.hist(df["score"].to_numpy(), bins=20, edgecolor="black", color="skyblue")
plt.title("Distribution of Review Scores")
plt.xlabel("Score")
plt.ylabel("Frequency")
plt.savefig("graphs/score_distribution.png", dpi=150)
plt.show()

# ---------------- Part 5: Insights ----------------
print("\n========== INSIGHTS ==========")

# 1. Which years had the highest average score?
print("\n1) Top 3 years by average score:")
print(yearly_scores.sort_values(ascending=False).head(3).round(3))

# 2. Did high scores increase over time?
#    Share (%) of "Excellent" games per year, then fit a straight line.
excellent_share = category_counts["Excellent"] / category_counts.sum(axis=1) * 100
slope = np.polyfit(excellent_share.index.to_numpy(),
                   excellent_share.to_numpy(), 1)[0]
print("\n2) Trend of 'Excellent' share:", round(slope, 3), "percentage points per year")
if slope > 0:
    print("   -> High scores INCREASED over time.")
else:
    print("   -> High scores did NOT increase over time.")

# 3. Does editors_choice go with high scores?
corr = df["editors_choice"].corr(df["score"])
print("\n3) Correlation between editors_choice and score:", round(corr, 3))
print("   Average score by editors_choice (0 = No, 1 = Yes):")
print(df.groupby("editors_choice")["score"].mean().round(3))
if corr > 0.4:
    print("   -> Editors' Choice games clearly tend to have higher scores.")
else:
    print("   -> Only a weak relationship.")

print("\nDone! All graphs are saved in the 'graphs' folder.")
