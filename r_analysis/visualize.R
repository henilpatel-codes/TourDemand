# =========================================================
# Tourist Demand Analytics - R Data Processing & Visualization
# =========================================================

# Demonstrates:
# R data processing + visualization using ggplot2 and dplyr
#
# Run from the MAIN project folder:
# Rscript r_analysis/visualize.R
#
# Project structure:
#
# TourDemand_updated_dashboard/
# ├── processed_reviews.csv
# ├── mapreduce/
# │   └── word_frequency_mapreduce.csv
# └── r_analysis/
#     ├── visualize.R
#     └── plots/
#
# =========================================================


# ---------------------------------------------------------
# 1. Load required libraries
# ---------------------------------------------------------

library(ggplot2)
library(dplyr)


# ---------------------------------------------------------
# 2. Create output folder
# ---------------------------------------------------------

dir.create(
  "r_analysis/plots",
  showWarnings = FALSE,
  recursive = TRUE
)


# ---------------------------------------------------------
# 3. Load processed dataset
# ---------------------------------------------------------

data <- read.csv(
  "processed_reviews.csv",
  stringsAsFactors = FALSE
)

cat("Total reviews loaded:", nrow(data), "\n")
cat(
  "Columns:",
  paste(colnames(data), collapse = ", "),
  "\n\n"
)


# ---------------------------------------------------------
# 4. Rating Distribution
# ---------------------------------------------------------

rating_summary <- data %>%
  group_by(Rating) %>%
  summarise(
    Count = n(),
    .groups = "drop"
  )

cat("Rating distribution:\n")
print(rating_summary)


# Create rating chart
p1 <- ggplot(
  rating_summary,
  aes(x = factor(Rating), y = Count)
) +
  geom_bar(
    stat = "identity",
    fill = "steelblue"
  ) +
  labs(
    title = "Rating Distribution (R)",
    x = "Rating",
    y = "Number of Reviews"
  ) +
  theme_minimal()


# Save rating chart
ggsave(
  "r_analysis/plots/rating_distribution_R.png",
  p1,
  width = 7,
  height = 5
)


# ---------------------------------------------------------
# 5. Sentiment Distribution
# ---------------------------------------------------------

sentiment_summary <- data %>%
  group_by(Sentiment) %>%
  summarise(
    Count = n(),
    .groups = "drop"
  )

cat("\nSentiment distribution:\n")
print(sentiment_summary)


# Create sentiment chart
p2 <- ggplot(
  sentiment_summary,
  aes(
    x = Sentiment,
    y = Count,
    fill = Sentiment
  )
) +
  geom_bar(
    stat = "identity"
  ) +
  labs(
    title = "Sentiment Distribution (R)",
    x = "Sentiment",
    y = "Number of Reviews"
  ) +
  theme_minimal()


# Save sentiment chart
ggsave(
  "r_analysis/plots/sentiment_distribution_R.png",
  p2,
  width = 7,
  height = 5
)


# ---------------------------------------------------------
# 6. Top Words from MapReduce
# ---------------------------------------------------------

word_freq <- read.csv(
  "mapreduce/word_frequency_mapreduce.csv",
  stringsAsFactors = FALSE
)

# Select top 15 words
top_words <- head(
  word_freq[order(-word_freq$count), ],
  15
)


# Create top words chart
p3 <- ggplot(
  top_words,
  aes(
    x = reorder(word, count),
    y = count
  )
) +
  geom_bar(
    stat = "identity",
    fill = "darkorange"
  ) +
  coord_flip() +
  labs(
    title = "Top 15 Words (MapReduce Output, Visualized in R)",
    x = "Word",
    y = "Frequency"
  ) +
  theme_minimal()


# Save top words chart
ggsave(
  "r_analysis/plots/top_words_R.png",
  p3,
  width = 7,
  height = 6
)


# ---------------------------------------------------------
# 7. Average Rating by Sentiment
# ---------------------------------------------------------

avg_rating_by_sentiment <- data %>%
  group_by(Sentiment) %>%
  summarise(
    AvgRating = round(mean(Rating), 2),
    .groups = "drop"
  )

cat("\nAverage rating by sentiment:\n")
print(avg_rating_by_sentiment)


# Save average rating table
write.csv(
  avg_rating_by_sentiment,
  "r_analysis/plots/avg_rating_by_sentiment.csv",
  row.names = FALSE
)


# ---------------------------------------------------------
# 8. Finish
# ---------------------------------------------------------

cat("\nAll plots saved inside r_analysis/plots/\n")