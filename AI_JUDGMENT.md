# AI judgment (M7)
## Where AI helped
Claude profiled the data, wrote the cleaning SQL, the experiment statistics, the dashboard and the first drafts of the memo and report. I used it to move faster, then checked and edited the output.

## How I checked it
- `check.py` recounts delivered orders, night share, night AOV, duplicates, UTC rows and test rows in pandas, without the SQL. The numbers match.
- Duplicate pairs agree on the IST time once the UTC copy is shifted, which confirms the conversion.
- `data_quality.py` shows 17,710 rows would land in the wrong day/night period if UTC were left unconverted.
- I re-derived the night margin by hand: net revenue 113.71 - rider 58.00 - packaging 7.00 - store 70.23 = -21.52.

## One place it was wrong
Its first SQL used `week` as a bare column alias, which failed. It then typed the packaging cost as a DECIMAL, which crashed the experiment script when mixed with float columns. Both were caught by running the code and fixed (`AS week`, `::DOUBLE`). Wrong code that runs is more dangerous than code that crashes, which is why the cross-checks above matter.

## Judgment calls I own
- Store cost is spread per store-week so empty store-nights are never dropped.
- Margin excludes refunds, following the cost sheet; refunds are reported separately.
- The city recommendation is a projection, not something the experiment tested.

<!-- Add one mistake you found yourself while reviewing the work. -->
