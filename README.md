ResPredict: Urban Dining Availability
A Python-based tool that aggregates real-time restaurant data across zip codes, analyzes reservation demand patterns, and recommends optimal dining times based on party size and cuisine preference.

Features

Restaurant Search — Queries the Yelp Fusion API across multiple zip codes, filtering by cuisine type and price range
Data Pipeline — Ingests and cleans 100+ venue records using Pandas, with automatic deduplication across zip codes
Peak Demand Analysis — Identifies high-demand time slots by cuisine type and visualizes occupancy trends with Matplotlib
Recommendation Logic — Suggests top venues and optimal booking times tailored to party size (with special handling for large groups of 6+)
Interactive CLI — Prompts the user for zip codes, cuisine, party size, price range, and dining window at runtime


Tech Stack

Python — Core language
Requests — Yelp Fusion API calls
Pandas — Data cleaning and structured storage
Matplotlib — Trend visualization
python-dotenv — Secure API key management (local)
Google Colab Secrets — Secure API key management (Colab)


Setup
Local

Clone the repo:

bash   git clone https://github.com/Tristan-Lowe/ResPredict.git
   cd ResPredict

Install dependencies:

bash   pip install requests pandas matplotlib python-dotenv

Create a .env file in the project root:

   YELP_API_KEY=your_yelp_api_key_here
Add from dotenv import load_dotenv; load_dotenv() at the top of the script.

Run:

bash   python respredict.py
Google Colab

Add your Yelp API key to Colab Secrets (🔑 icon in left sidebar) as YELP_API_KEY with Notebook access enabled.
Open the notebook and run all cells.


Get a free Yelp API key at: https://www.yelp.com/developers/v3/manage_app


Usage
When you run the script, you will be prompted to enter:
Enter zip code(s) to search (comma-separated, e.g. 95112, 95113): 95112, 95113
Enter cuisine type (or press Enter for 'american'): sushi
Enter party size (e.g. 2, 6, 10): 8
Price filter — 1=$  2=$$  3=$$$  4=$$$$  (press Enter to skip): 2
Preferred dining window — 1=Lunch  2=Dinner  (press Enter for all): 2
The tool will then output:

Top 5 venue recommendations ranked by capacity (large groups) or rating (small groups)
The optimal time slot to book based on historical demand patterns
Two charts: venue scarcity by zip code, and peak demand hours by cuisine


Output Examples
OutputDescriptionscarcity_by_zip.pngBar chart of available venues per zip codepeak_demand_sushi.pngLine chart of hourly reservation demand for selected cuisine

Project Structure
ResPredict/
├── respredict.py       # Main script
├── .gitignore          # Excludes .env, cache, and chart outputs
└── README.md           # This file

Notes

Peak demand data is simulated to represent real-world reservation scarcity patterns. In a production version this would connect to a live reservations API such as OpenTable or Resy.
The recommendation logic is heuristic-based: large groups are routed to high-volume venues (by review count as a capacity proxy), while smaller groups are ranked by rating.


Author
Tristan Lowe — github.com/Tristan-Lowe
