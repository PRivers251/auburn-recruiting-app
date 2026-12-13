# Auburn Recruiting Tracker

Tracks Auburn football recruiting using On3's public data.

**Transfer Portal**
- **Committed**: portal players who have committed to Auburn
- **Predicted**: uncommitted portal players with an On3 prediction for Auburn
- **Leaving**: Auburn players who have entered (or are expected to enter) the portal

**High School**
- **Committed**: Auburn's commits and signees for the current class
- **Flip Watch**: recruits committed elsewhere (not yet signed) whom On3 predicts to Auburn
- **Visits**: official and unofficial visits to Auburn, grouped by date (upcoming first)

The prediction tabs have a minimum Auburn % slider (default 50%). On3's public API doesn't
list uncommitted high school recruits, so those can't be shown.

## Running locally

```sh
cd auburn-transfer-tracker-backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python index.py
```

Then open http://localhost:5000. The backend serves the frontend too, so that's the only thing to run.

## API

- `GET /get-auburn-transfer-players`: `year` defaults to the current portal cycle (rolls over in August).
- `GET /get-auburn-recruits`: `year` defaults to the current recruiting class (rolls over in December, after the early signing period).

Both accept `refresh=true` to skip the 5-minute cache.

Visits aren't in On3's API, so they're read from the JSON embedded in On3's public
Auburn visits page (`on3.com/college/auburn-tigers-1894/football/<year>/visits/`).
That page is fetched at most once an hour per class, with a self-identifying user agent,
and `refresh` doesn't bypass that. If On3 changes the page, the Visits tab shows an
error and the rest of the app keeps working. Full older cycles can take ~40s on the first request.
