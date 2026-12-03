# Independent R / dplyr reproduction of core descriptive results.
# Run from repository root in RStudio or with Rscript scripts/analysis.R.
library(dplyr)
library(ggplot2)
raw <- read.csv2("data/raw/titanic.txt", na.strings = c("", "NA"),
                 stringsAsFactors = FALSE)
passengers <- raw |>
  filter(!if_all(everything(), is.na)) |>
  mutate(family_size = sibsp + parch + 1,
         family_band = case_when(family_size == 1 ~ "No listed relatives",
                                 family_size <= 4 ~ "2–4",
                                 TRUE ~ "5+"))
stopifnot(nrow(passengers) == 1309, sum(passengers$survived) == 500)
class_sex <- passengers |>
  group_by(pclass, sex) |>
  summarise(n = n(), survived = sum(survived),
            rate = mean(survived), .groups = "drop")
family <- passengers |>
  group_by(family_band) |>
  summarise(n = n(), survived = sum(survived),
            rate = mean(survived), .groups = "drop")
print(class_sex)
print(family)
dir.create("outputs/r", recursive = TRUE, showWarnings = FALSE)
write.csv(class_sex, "outputs/r/class_sex.csv", row.names = FALSE)
write.csv(family, "outputs/r/family.csv", row.names = FALSE)
p <- ggplot(class_sex, aes(factor(pclass), rate, fill = sex)) +
  geom_col(position = "dodge") +
  labs(x = "Passenger class", y = "Observed survival", fill = "Sex") +
  scale_y_continuous(labels = scales::label_percent()) + theme_minimal()
ggsave("outputs/r/class_sex.png", p, width = 8, height = 5, dpi = 150)
