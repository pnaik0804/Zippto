# Zippto Night Owl

```
pip install duckdb pandas numpy scipy
python run.py          # clean, build economics, print the 12 answers
python experiment.py   # randomisation, effects, weekly novelty check
```

- `sql/01_clean.sql`: UTC to IST, city names, duplicates, test orders, refunds.
- `sql/02_economics.sql`: contribution margin and night store costs.
- `sql/03_questions.sql`: the 12 business questions.
- Put the dataset files in `data/`.
