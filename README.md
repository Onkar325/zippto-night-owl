# Zippto Night Owl: are late-night orders making or losing money?
**Answer: losing.** Since launch (28 Sep), night orders earn **-INR 21.52** each; day orders earn **+INR 97.17**. Free night delivery lifted night orders per user 14.9% in total, but the lift faded to about zero by week 8 while margin per user fell INR 12.48.
**Recommendation:** end free night delivery; keep nights in Bengaluru and Mumbai on a 4-week review; stop them in Gurugram and Hyderabad.

- Live dashboard: ADD YOUR STREAMLIT LINK
- CFO memo (1 page): [memo.pdf](memo.pdf) | Report: [report.pdf](report.pdf) | AI judgment: [AI_JUDGMENT.md](AI_JUDGMENT.md)

## Where each requirement lives
| Requirement | File |
|---|---|
| M1 Data quality | `data_quality.py` -> `outputs/data_quality.csv`; cleaning in `analysis.py`; checks in `check.py` |
| M2 Unit economics | `economics.py` -> `outputs/unit_economics.csv` (city × hour band) |
| M3 The 12 questions | `outputs/answers.md` (answer + SQL for each) |
| M4 Experiment | `experiment.py` -> `outputs/experiment.csv`, `balance.csv`, `weekly_lift.csv` |
| M5 Dashboard | `app.py` (filters, drill-down, experiment, unit economics, data quality, SQL box) |
| M6 CFO memo | `memo.pdf` |
| M7 AI judgment | `AI_JUDGMENT.md` |
| Bonus | `forecast.py` (4-week forecast), day orders in the report, "Ask the data" SQL tab |

## Run
Put the dataset's `orders.csv` in `data/` (not committed, 37 MB), then:

    pip install -r requirements.txt
    python profile.py
    python analysis.py
    python check.py
    python data_quality.py
    python economics.py
    python experiment.py
    python forecast.py
    python make_report.py
    streamlit run app.py
