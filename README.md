# ResPredict: Urban Dining Availability

A Python command-line tool that pulls restaurant data from the Yelp Fusion API across zip codes, ranks venues for your party size, and suggests when to book.

**Web version:** [respredict-web.vercel.app](https://respredict-web.vercel.app) ([source](https://github.com/Tristan-Lowe/respredict-web)). It runs on fictional sample venues when no Yelp key is set.

> Demand by time slot is simulated. A production version would need a live reservations API such as OpenTable or Resy.

## Features

- **Search:** queries Yelp for each zip code, filtered by cuisine and price
- **Cleaning:** loads the results into pandas and removes venues that appear under more than one zip code
- **Recommendations:** ranks by review count for groups of 6 or more (a stand-in for capacity) and by rating for smaller groups
- **Booking time:** suggests the least busy slot for the cuisine and dining window
- **Charts:** venues per zip code and demand by hour, saved as PNGs

## Setup

```bash
git clone https://github.com/Tristan-Lowe/ResPredict.git
cd ResPredict
pip install -r requirements.txt
```

Create a `.env` file with your [Yelp API key](https://www.yelp.com/developers/v3/manage_app):

```
YELP_API_KEY=your_yelp_api_key_here
```

Then run it:

```bash
python respredict.py
```

In Google Colab, add `YELP_API_KEY` under Secrets with notebook access on, then paste `respredict.py` into a cell.

## Example input

```
Enter zip code(s) to search (comma-separated, e.g. 95112, 95113): 95112, 95113
Enter cuisine type (or press Enter for 'american'): sushi
Enter party size (e.g. 2, 6, 10): 8
Price filter: 2
Preferred dining window: 2
```

It prints the top 5 venues and a suggested time, then saves `scarcity_by_zip.png` and `peak_demand_sushi.png`.

## Tests

```bash
pip install pytest
python -m pytest
```

## Author

Tristan Lowe, [github.com/Tristan-Lowe](https://github.com/Tristan-Lowe)
