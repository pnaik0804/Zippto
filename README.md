# Zippto Night Owl

- Live dashboard: https://zippto-night-owl6.streamlit.app
- Report with CFO memo: [REPORT.pdf](REPORT.pdf)

## Run it
Put the dataset CSVs in `data/`, then:
```
pip install -r requirements.txt numpy scipy
python run.py          # clean, build economics, print the 12 answers
python experiment.py   # randomisation, effects, weekly novelty check
python export.py       # build the dashboard data file
streamlit run dashboard.py
```

## Files
- `sql/01_clean.sql`: UTC to IST, city names, duplicates, test orders, refunds.
- `sql/02_economics.sql`: contribution margin and night store costs.
- `sql/03_questions.sql`: the 12 business questions.
- `experiment.py`: free delivery against control.
- `forecast.py`: 4-week night demand forecast with a backtest.
- `chat.py`: ask the data (needs `GEMINI_API_KEY` in Streamlit secrets).
