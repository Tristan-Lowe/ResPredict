
import os
import requests
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass  # Colab reads the key from Secrets instead

# ==========================================
# CONFIGURATION
# ==========================================
# LOCAL: Store your key in a .env file
# COLAB: Use Colab Secrets (key icon in sidebar), then:
#   from google.colab import userdata
#   YELP_API_KEY = userdata.get('YELP_API_KEY')

def load_api_key() -> str:
    """
    Loads Yelp API key from environment.
    Supports both local .env files and Google Colab Secrets.
    """
    # Try local environment first (.env or an exported variable)
    key = os.getenv("YELP_API_KEY")
    if key:
        return key

    # Try Google Colab Secrets
    try:
        from google.colab import userdata
        key = userdata.get("YELP_API_KEY")
        if key:
            return key
    except (ImportError, Exception):
        pass  # Not running in Colab, or secret not set

    raise EnvironmentError(
        "\n[!] YELP_API_KEY not found.\n"
        "    LOCAL:  Create a .env file with: YELP_API_KEY=your_key_here\n"
        "    COLAB:  Add your key via the Secrets panel (left sidebar) as YELP_API_KEY.\n"
        "    Regenerate key at: https://www.yelp.com/developers/v3/manage_app"
    )

YELP_API_KEY = load_api_key()
HEADERS      = {"Authorization": f"Bearer {YELP_API_KEY}"}
SEARCH_URL   = "https://api.yelp.com/v3/businesses/search"

# Simulated time-slot scarcity data (0.0 = open, 1.0 = fully booked).
# Stands in for a real reservations API (e.g., OpenTable, Resy).
PEAK_DEMAND_SIMULATION = {
    "sushi":    {"12:00": 0.85, "13:00": 0.90, "18:00": 0.95, "19:00": 0.98, "20:00": 0.92},
    "italian":  {"12:00": 0.60, "13:00": 0.75, "18:00": 0.88, "19:00": 0.95, "20:00": 0.97},
    "american": {"11:00": 0.70, "12:00": 0.80, "13:00": 0.85, "18:00": 0.78, "19:00": 0.83},
    "mexican":  {"12:00": 0.65, "13:00": 0.70, "18:00": 0.80, "19:00": 0.88, "20:00": 0.90},
    "chinese":  {"12:00": 0.72, "13:00": 0.78, "18:00": 0.85, "19:00": 0.90, "20:00": 0.88},
    "indian":   {"12:00": 0.55, "13:00": 0.65, "18:00": 0.82, "19:00": 0.89, "20:00": 0.91},
    "thai":     {"12:00": 0.60, "13:00": 0.68, "18:00": 0.80, "19:00": 0.87, "20:00": 0.85},
}

SUPPORTED_CUISINES = sorted(PEAK_DEMAND_SIMULATION.keys())
PRICE_LABELS       = {"1": "$", "2": "$$", "3": "$$$", "4": "$$$$"}


# ==========================================
# USER INPUT FLOW
# ==========================================
def get_user_inputs() -> dict:
    """
    Interactive CLI prompts to collect search parameters from the user.
    Returns a dict of validated inputs.
    """
    print("\n" + "=" * 50)
    print("  ResPredict: Urban Dining Availability")
    print("=" * 50)

    # --- Zip Codes ---
    while True:
        raw = input("\nEnter zip code(s) to search (comma-separated, e.g. 95112, 95113): ").strip()
        zips = [z.strip() for z in raw.split(",") if z.strip()]
        if zips and all(z.isdigit() and len(z) == 5 for z in zips):
            break
        print("  [!] Please enter valid 5-digit US zip codes.")

    # --- Cuisine ---
    print(f"\nSupported cuisines: {', '.join(SUPPORTED_CUISINES)}")
    while True:
        cuisine = input("Enter cuisine type (or press Enter for 'american'): ").strip().lower()
        if cuisine == "":
            cuisine = "american"
        if cuisine in SUPPORTED_CUISINES:
            break
        print(f"  [!] '{cuisine}' not recognized. Choose from: {', '.join(SUPPORTED_CUISINES)}")

    # --- Party Size ---
    while True:
        raw = input("\nEnter party size (e.g. 2, 6, 10): ").strip()
        if raw.isdigit() and int(raw) >= 1:
            party_size = int(raw)
            break
        print("  [!] Please enter a positive whole number.")

    # --- Price Filter (optional) ---
    print("\nPrice filter (optional):")
    print("  1 = $   2 = $$   3 = $$$   4 = $$$$   (press Enter to skip)")
    while True:
        price = input("Your choice: ").strip()
        if price == "":
            price = None
            break
        if price in PRICE_LABELS:
            print(f"  Filtering for {PRICE_LABELS[price]} venues.")
            break
        print("  [!] Enter 1, 2, 3, 4, or press Enter to skip.")

    # --- Time Slot Preference (optional) ---
    print("\nPreferred dining window (optional):")
    print("  1 = Lunch (11:00-14:00)   2 = Dinner (17:00-21:00)   (press Enter for all)")
    window_map = {"1": "lunch", "2": "dinner", "": "all"}
    while True:
        window = input("Your choice: ").strip()
        if window in window_map:
            time_window = window_map[window]
            break
        print("  [!] Enter 1, 2, or press Enter to skip.")

    return {
        "zips":        zips,
        "cuisine":     cuisine,
        "party_size":  party_size,
        "price":       price,
        "time_window": time_window,
    }


# ==========================================
# 1. DATA PIPELINE (INGESTION)
# ==========================================
def get_restaurant_data(zip_code: str, cuisine: str = "american", price: str = None) -> list:
    """
    Fetches restaurant data from the Yelp Fusion API.

    Args:
        zip_code: Target zip code.
        cuisine:  Cuisine keyword.
        price:    Optional Yelp price tier ("1" to "4").
    """
    params = {
        "location": zip_code,
        "term":     cuisine + " restaurant",
        "limit":    50,
        "offset":   0,
    }
    if price:
        params["price"] = price

    try:
        response = requests.get(SEARCH_URL, headers=HEADERS, params=params, timeout=15)
        body = response.json()
    except requests.RequestException as e:
        print(f"  [!] Request failed for zip {zip_code}: {type(e).__name__}")
        return []

    if response.status_code == 200:
        return body.get("businesses", [])
    else:
        err = body.get("error", {}).get("description", "Unknown error")
        print(f"  [!] Error {response.status_code} for zip {zip_code}: {err}")
        return []


# ==========================================
# 2. DATA CLEANING & TRANSFORMATION (PANDAS)
# ==========================================
def process_to_dataframe(raw_list: list) -> pd.DataFrame:
    """
    Cleans and structures raw Yelp results.
    Deduplicates by business ID across zip codes.
    """
    if not raw_list:
        return pd.DataFrame()

    df = pd.DataFrame(raw_list)

    df["zip_code"]   = df["location"].apply(lambda x: x.get("zip_code"))
    df["city"]       = df["location"].apply(lambda x: x.get("city"))
    df["categories"] = df["categories"].apply(
        lambda cats: ", ".join([c["title"] for c in cats]) if isinstance(cats, list) else ""
    )

    cols = ["id", "name", "rating", "review_count", "price", "zip_code", "city", "categories"]
    # Yelp leaves out price when no venue in the results has one
    df   = df.reindex(columns=cols).dropna(subset=["zip_code"])

    before = len(df)
    df     = df.drop_duplicates(subset=["id"]).reset_index(drop=True)
    dupes  = before - len(df)
    if dupes:
        print(f"  [i] Removed {dupes} duplicate venue(s) across zip codes.")

    return df


# ==========================================
# 3. RECOMMENDATION LOGIC
# ==========================================
def recommend_dining(df: pd.DataFrame, party_size: int = 1, cuisine: str = None) -> pd.DataFrame | str:
    """
    Returns top venue recommendations based on party size.
    Large groups (6+)  -> sort by review_count (capacity proxy).
    Small groups       -> sort by rating.
    """
    if df.empty:
        return "No venues found for your search criteria."

    subset = df.copy()
    if cuisine:
        matches = subset[subset["categories"].str.contains(cuisine, case=False, na=False)]
        # Yelp may tag a sushi place only as "Japanese", so keep its results if none match by name
        if not matches.empty:
            subset = matches

    if party_size >= 6:
        print(f"  [i] Large group ({party_size}+): prioritizing high-capacity venues.")
        subset = subset.sort_values(by="review_count", ascending=False)
    else:
        subset = subset.sort_values(by="rating", ascending=False)

    cols = ["name", "rating", "review_count", "price", "zip_code", "categories"]
    return subset[cols].head(5).reset_index(drop=True)


def suggest_optimal_time(cuisine: str, party_size: int = 1, time_window: str = "all") -> str:
    """
    Recommends the least-competitive reservation time for a given cuisine.
    Filters by lunch/dinner window if specified.
    """
    data = PEAK_DEMAND_SIMULATION.get(cuisine.lower())
    if not data:
        return f"No time-slot data available for '{cuisine}'."

    lunch_hours  = {"11:00", "12:00", "13:00", "14:00"}
    dinner_hours = {"17:00", "18:00", "19:00", "20:00", "21:00"}

    if time_window == "lunch":
        data = {t: s for t, s in data.items() if t in lunch_hours}
    elif time_window == "dinner":
        data = {t: s for t, s in data.items() if t in dinner_hours}

    if not data:
        return "No time-slot data available for that dining window."

    threshold = 0.80 if party_size >= 6 else 0.90
    available = {t: s for t, s in data.items() if s < threshold}

    if not available:
        best = min(data, key=data.get)
        return (f"All slots are in high demand for {cuisine.title()}.\n"
                f"  Least competitive: {best} ({data[best]:.0%} booked) — book well in advance.")

    best = min(available, key=available.get)
    return (f"Recommended time for party of {party_size}: {best} "
            f"({available[best]:.0%} demand — good availability).")


# ==========================================
# 4. TREND ANALYSIS & VISUALIZATION
# ==========================================
def visualize_scarcity_by_zip(df: pd.DataFrame) -> None:
    """Bar chart: available venue count per zip code."""
    if df.empty:
        print("  [!] No data to visualize.")
        return

    zip_counts = df["zip_code"].value_counts().sort_index()

    plt.style.use("ggplot")
    fig, ax = plt.subplots(figsize=(10, 6))
    bars = ax.bar(zip_counts.index, zip_counts.values, color="steelblue", edgecolor="white")

    ax.set_title("Urban Dining Scarcity: Available Venues by Zip Code", fontsize=14, fontweight="bold")
    ax.set_xlabel("Zip Code", fontsize=12)
    ax.set_ylabel("Number of Available Venues", fontsize=12)
    ax.yaxis.set_major_locator(ticker.MaxNLocator(integer=True))
    ax.bar_label(bars, padding=3, fontsize=10)
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()
    plt.savefig("scarcity_by_zip.png", dpi=150)
    plt.show()
    print("  [✓] Chart saved: scarcity_by_zip.png")


def visualize_peak_demand(cuisine: str, time_window: str = "all") -> None:
    """Line chart: simulated reservation demand by hour for the selected cuisine."""
    data = PEAK_DEMAND_SIMULATION.get(cuisine.lower())
    if not data:
        print(f"  [!] No peak demand data for '{cuisine}'.")
        return

    lunch_hours  = {"11:00", "12:00", "13:00", "14:00"}
    dinner_hours = {"17:00", "18:00", "19:00", "20:00", "21:00"}
    if time_window == "lunch":
        data = {t: s for t, s in data.items() if t in lunch_hours}
    elif time_window == "dinner":
        data = {t: s for t, s in data.items() if t in dinner_hours}

    if not data:
        print("  [!] No data for that time window.")
        return

    hours  = list(data.keys())
    scores = [v * 100 for v in data.values()]

    plt.style.use("ggplot")
    fig, ax = plt.subplots(figsize=(10, 5))
    ax.plot(hours, scores, marker="o", linewidth=2.5, color="tomato", label=cuisine.title())
    ax.axhline(y=90, color="gray", linestyle="--", linewidth=1, label="High Demand Threshold (90%)")
    ax.fill_between(hours, scores, alpha=0.15, color="tomato")

    ax.set_title(f"Peak Demand Hours — {cuisine.title()} Restaurants", fontsize=14, fontweight="bold")
    ax.set_xlabel("Time Slot", fontsize=12)
    ax.set_ylabel("Estimated Occupancy (%)", fontsize=12)
    ax.set_ylim(0, 105)
    ax.legend()
    plt.tight_layout()
    fname = f"peak_demand_{cuisine.lower()}.png"
    plt.savefig(fname, dpi=150)
    plt.show()
    print(f"  [✓] Chart saved: {fname}")


# ==========================================
# MAIN EXECUTION
# ==========================================
if __name__ == "__main__":
    inputs = get_user_inputs()

    zips        = inputs["zips"]
    cuisine     = inputs["cuisine"]
    party_size  = inputs["party_size"]
    price       = inputs["price"]
    time_window = inputs["time_window"]

    # --- 1. Ingest ---
    print(f"\n[1] Searching for {cuisine.title()} restaurants in {zips}...")
    all_restaurants = []
    for z in zips:
        print(f"  Fetching zip {z}...")
        data = get_restaurant_data(z, cuisine=cuisine, price=price)
        all_restaurants.extend(data)
    print(f"  Raw records fetched: {len(all_restaurants)}")

    # --- 2. Clean ---
    print("\n[2] Cleaning and structuring data...")
    master_df = process_to_dataframe(all_restaurants)
    print(f"  Unique venues after deduplication: {len(master_df)}")

    if master_df.empty:
        print("\n[!] No results found. Try different zip codes or cuisine.")
    else:
        # --- 3. Recommend ---
        print(f"\n[3] Top recommendations for party of {party_size}:")
        print(recommend_dining(master_df, party_size=party_size, cuisine=cuisine))

        print(f"\n     Best time to book:")
        print(f"     {suggest_optimal_time(cuisine, party_size=party_size, time_window=time_window)}")

        # --- 4. Visualize ---
        print("\n[4] Generating visualizations...")
        visualize_scarcity_by_zip(master_df)
        visualize_peak_demand(cuisine, time_window=time_window)

    print("\n[✓] ResPredict run complete.")
