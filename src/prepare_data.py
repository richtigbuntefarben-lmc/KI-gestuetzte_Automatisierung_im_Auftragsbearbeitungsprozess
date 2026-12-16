"""
Prepare master data from the UCI Online Retail II dataset.

Phase 4, task 4.2: create customer and product master data.
Phase 4, task 4.3: prepare historical orders.
Prices are converted from GBP to EUR (see EUR_PER_GBP).
    data/master_data/products.csv           (100 products)
    data/master_data/customers.csv          (50 customers)
    data/master_data/postal_areas.csv       (postcode and city per country)
    data/master_data/customer_branches.csv  (delivery addresses, 1-3 per customer)
    data/historical/orders.csv              (500 orders, one row per order line)

The raw file is not part of the repository. Download it from
https://archive.ics.uci.edu/dataset/502/online+retail+ii
and save it as data/raw/online_retail_II.xlsx.

Usage (from the project folder):
    python src/prepare_data.py
    python src/prepare_data.py --raw data/raw/online_retail_II.xlsx --seed 42

Requirements: pandas, openpyxl

All selections are reproducible: the same raw file and seed always produce
the same CSV files.
"""

import argparse
import random
import re
import unicodedata
from datetime import date, datetime, timedelta
from pathlib import Path

import pandas as pd

RAW_FILE = Path("data/raw/online_retail_II.xlsx")
OUT_DIR = Path("data/master_data")
HISTORY_FILE = Path("data/historical/orders.csv")
SEED = 42

N_PRODUCTS = 100
N_VARIANT_GROUPS = 5          # product families with colour variants (e.g. 85099B / 85099C)
MIN_INVOICES_PER_CUSTOMER = 3

N_HISTORICAL_ORDERS = 500
MIN_ORDERS_PER_CUSTOMER = 3   # every customer appears in the order history
# The raw data covers Dec 2009 - Dec 2011. Orders are moved into this period
# so that the history looks current (see move_date).
HISTORY_START = date(2023, 1, 1)
HISTORY_END = date(2026, 11, 30)

# 25 customers from the UK, 25 from other countries
CUSTOMER_QUOTAS = {
    "United Kingdom": 25,
    "Germany": 5,
    "France": 4,
    "Switzerland": 3,
    "Austria": 3,
    "Belgium": 3,
    "Ireland": 3,
    "Netherlands": 2,
    "Spain": 2,
}

# Country names in the raw data that are standardised for the master data
COUNTRY_NAMES = {"EIRE": "Ireland"}

# Prices in the raw data are in pounds sterling (GBP). They are converted to euros
# with a fixed rate: ECB annual average 2011, 1 EUR = 0.8679 GBP -> 1 GBP = 1.1522 EUR.
EUR_PER_GBP = round(1 / 0.8679, 4)

# Real product codes: five digits, optionally followed by a variant suffix (e.g. 79323P)
PRODUCT_CODE = re.compile(r"^\d{5}[A-Za-z]{0,2}$")


# ---------------------------------------------------------------------------
# Loading and cleansing
# ---------------------------------------------------------------------------

def load_raw(path: Path) -> pd.DataFrame:
    """Read all sheets of the raw file and combine them into one table."""
    sheets = pd.read_excel(path, sheet_name=None,
                           dtype={"Invoice": str, "StockCode": str})
    return pd.concat(sheets.values(), ignore_index=True)


def clean_sales(raw: pd.DataFrame) -> pd.DataFrame:
    """Keep only genuine sales lines that are usable for master data.

    Removes cancellations (C), bookkeeping corrections (A), non-product codes
    (postage, fees, vouchers ...), lines without customer, quantity or price,
    and exact duplicates. Trims whitespace in descriptions.
    """
    df = raw.copy()
    df["Invoice"] = df["Invoice"].astype(str).str.strip()
    df["StockCode"] = df["StockCode"].astype(str).str.strip().str.upper()
    df["Description"] = df["Description"].astype("string").str.strip()
    df = df.drop_duplicates()

    is_sale = (
        ~df["Invoice"].str.upper().str.startswith(("C", "A"))
        & df["StockCode"].str.match(PRODUCT_CODE)
        & df["Description"].notna()
        & (df["Quantity"] > 0)
        & (df["Price"] > 0)
        & df["Customer ID"].notna()
    )
    df = df[is_sale].copy()
    df["Customer ID"] = df["Customer ID"].astype(int).astype(str)
    df["Country"] = df["Country"].replace(COUNTRY_NAMES)
    return df


# ---------------------------------------------------------------------------
# Products
# ---------------------------------------------------------------------------

def select_products(sales: pd.DataFrame, n: int, n_variant_groups: int) -> list[str]:
    """Pick the most frequently ordered products and add colour variants.

    Variants share the same five-digit base code (e.g. 85099B, 85099C, 85099F)
    and differ only in colour or design. They are deliberately included as test
    cases for ambiguous matches (FA-19).
    """
    popularity = sales.groupby("StockCode")["Invoice"].nunique().sort_values(ascending=False)
    base = popularity.index.str[:5]

    # Base codes with at least two variants, ranked by popularity
    variant_bases = (pd.Series(popularity.index, index=base)
                       .groupby(level=0).size())
    variant_bases = [b for b in dict.fromkeys(base) if variant_bases.get(b, 0) >= 2]

    selected: list[str] = []
    for b in variant_bases[:n_variant_groups]:
        family = [c for c in popularity.index if c[:5] == b][:3]
        selected.extend(c for c in family if c not in selected)

    for code in popularity.index:
        if len(selected) >= n:
            break
        if code not in selected:
            selected.append(code)
    return selected[:n]


COLOURS = {  # English word in description -> German colour name
    "PINK": "Pink", "RED": "Rot", "BLUE": "Blau", "WHITE": "Weiß", "BLACK": "Schwarz",
    "GREEN": "Grün", "IVORY": "Elfenbein", "CREAM": "Creme", "GOLD": "Gold",
    "SILVER": "Silber", "PURPLE": "Lila", "YELLOW": "Gelb", "ORANGE": "Orange",
    "GREY": "Grau", "BROWN": "Braun", "ASSORTED COLOUR": "Mehrfarbig",
}

FORMATS = {
    "JUMBO": "Jumbo", "LARGE": "Groß", "MEDIUM": "Mittel", "SMALL": "Klein", "MINI": "Mini",
}

CATEGORIES = [  # keyword in description -> German category (first match wins)
    (("BUNTING", "PAPER CHAIN", "PARTY", "CHRISTMAS"), "Feste und Saisonartikel"),
    (("LIGHT", "LANTERN", "T-LIGHT", "CANDLE"), "Beleuchtung und Kerzen"),
    (("BAG", "SHOPPER"), "Taschen"),
    (("CAKE CASE", "CAKESTAND", "BAKING", "LUNCH BOX", "BOWL", "MUG", "CUP", "PLATE",
      "TEA", "NAPKIN", "JAR", "BOTTLE", "APRON", "CUTLERY", "SPOON", "GLASS"), "Küche und Tisch"),
    (("FRAME", "SIGN", "CHALKBOARD", "HEART", "ORNAMENT", "DECORATION", "WICKER",
      "BLOCK WORD", "CLOCK", "HOOK", "HANGER"), "Wohndekoration"),
    (("BOX", "TIN", "STORAGE", "HOLDER", "BASKET"), "Aufbewahrung"),
    (("CARD", "WRAP", "STICKER", "NOTEBOOK", "PENCIL", "PEN "), "Papier und Schreibwaren"),
]


def first_match(description: str, mapping: dict) -> str | None:
    """Return the value of the word that appears first in the description."""
    hits = []
    for word, value in mapping.items():
        found = re.search(rf"\b{re.escape(word)}\b", description)
        if found:
            hits.append((found.start(), value))
    return min(hits)[1] if hits else None


def derive_category(description: str) -> str:
    for keywords, category in CATEGORIES:
        if any(k in description for k in keywords):
            return category
    return "Sonstiges"


def derive_unit(description: str) -> str:
    if re.search(r"\bPACK OF\b|\bPACK\b", description):
        return "Packung"
    if re.search(r"\bSET\b|\bSET/\d+|\bSET OF\b|\d+ PC\b|\d+ PIECE\b", description):
        return "Set"
    return "Stück"


def build_products(sales: pd.DataFrame, codes: list[str]) -> pd.DataFrame:
    """One row per product. Name = most frequent cleaned description,
    price = median unit price of all sales, converted from GBP to EUR."""
    rows = []
    for code in codes:
        lines = sales[sales["StockCode"] == code]
        name = re.sub(r"\s+", " ", lines["Description"].mode().iloc[0]).strip()
        upper = name.upper()
        rows.append({
            "article_number": code,
            "name": name,
            "category": derive_category(upper),
            "color": first_match(upper, COLOURS),
            "format": first_match(upper, FORMATS),
            "unit": derive_unit(upper),
            "unit_price": round(float(lines["Price"].median()) * EUR_PER_GBP, 2),
            "active": True,
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Customers
# ---------------------------------------------------------------------------

def select_customers(sales: pd.DataFrame, product_codes: list[str],
                     quotas: dict[str, int], min_invoices: int) -> pd.DataFrame:
    """Pick the customers who ordered the selected products most often,
    respecting a quota per country so that several countries are represented."""
    relevant = sales[sales["StockCode"].isin(product_codes)]
    stats = (relevant.groupby(["Customer ID", "Country"])["Invoice"].nunique()
                     .reset_index(name="invoices"))
    stats = stats[stats["invoices"] >= min_invoices]

    chosen = []
    for country, quota in quotas.items():
        candidates = (stats[stats["Country"] == country]
                      .sort_values(["invoices", "Customer ID"], ascending=[False, True]))
        if len(candidates) < quota:
            raise ValueError(f"Not enough customers for {country}: "
                             f"{len(candidates)} available, {quota} required")
        chosen.append(candidates.head(quota))
    return pd.concat(chosen, ignore_index=True)


SURNAMES = {
    "United Kingdom": ["Hartley", "Ashworth", "Pemberton", "Whitmore", "Fairbanks", "Cartwright",
                       "Holloway", "Thornbury", "Kingsley", "Langford", "Mallory", "Pickering",
                       "Radcliffe", "Sutton", "Wexford", "Blackwood", "Hawthorne", "Merriweather",
                       "Ellsworth", "Greenhalgh", "Ingram", "Lockwood", "Ormsby", "Stanwick",
                       "Tilbury", "Underhill", "Wainwright", "Yardley", "Buckland", "Coverdale"],
    "Germany": ["Zipf", "Lindner", "Hofmeister", "Brenner", "Kessler", "Vogt", "Steinbach"],
    "France": ["Moreau", "Lefèvre", "Girard", "Rousseau", "Fontaine", "Chevalier", "Marchand"],
    "Spain": ["Navarro", "Ortega", "Delgado", "Herrera"],
    "Belgium": ["Peeters", "Janssens", "Claes", "Wouters"],
    "Netherlands": ["de Vries", "Bakker", "Visser", "Smit"],
    "Switzerland": ["Brunner", "Gerber", "Keller", "Huber"],
    "Austria": ["Pichler", "Gruber", "Eder", "Moser"],
    "Ireland": ["O'Brien", "Gallagher", "Brennan", "Doyle"],
    "Portugal": ["Ferreira", "Carvalho", "Teixeira"],
    "Italy": ["Ricci", "Colombo", "Marino"],
}

BUSINESS_TYPES = {
    "United Kingdom": ["Gifts", "Home & Gifts", "Trading", "Interiors", "Gift Wholesale"],
    "Germany": ["Geschenkartikel", "Wohnaccessoires", "Handel", "Dekoration"],
    "France": ["Cadeaux", "Décoration", "Maison"],
    "Spain": ["Regalos", "Decoración", "Hogar"],
    "Belgium": ["Geschenken", "Interieur", "Cadeaux"],
    "Netherlands": ["Cadeaus", "Wonen", "Handel"],
    "Switzerland": ["Geschenke", "Wohnen", "Handel"],
    "Austria": ["Geschenkartikel", "Wohnen", "Handel"],
    "Ireland": ["Gifts", "Home & Gifts", "Trading"],
    "Portugal": ["Presentes", "Decoração", "Casa"],
    "Italy": ["Regali", "Casa", "Decorazioni"],
}

LEGAL_FORMS = {
    "United Kingdom": "Ltd", "Germany": "GmbH", "France": "SARL", "Spain": "S.L.",
    "Belgium": "BV", "Netherlands": "B.V.", "Switzerland": "AG", "Austria": "GmbH",
    "Ireland": "Ltd", "Portugal": "Lda.", "Italy": "S.r.l.",
}


def slugify(text: str) -> str:
    """'Zipf Geschenkartikel GmbH' -> 'zipf-geschenkartikel-gmbh' (ASCII only)."""
    text = text.replace("ß", "ss").replace("&", "and")
    for umlaut, repl in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("Ä", "Ae"), ("Ö", "Oe"), ("Ü", "Ue")):
        text = text.replace(umlaut, repl)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def build_customers(selected: pd.DataFrame, seed: int) -> pd.DataFrame:
    """Add synthetic company names and e-mail domains.

    Domains use the reserved top-level domain .example, so they can never
    belong to a real company.
    """
    rng = random.Random(seed)
    pools = {c: rng.sample(names, len(names)) for c, names in SURNAMES.items()}
    used_names: set[str] = set()
    rows = []
    for _, row in selected.iterrows():
        country = row["Country"]
        surname = pools[country].pop()
        business = rng.choice(BUSINESS_TYPES[country])
        name = f"{surname} {business} {LEGAL_FORMS[country]}"
        if name in used_names:  # safety net, should not happen
            name = f"{surname} {business} {rng.randint(2, 9)} {LEGAL_FORMS[country]}"
        used_names.add(name)
        domain = slugify(f"{surname} {business}") + ".example"
        rows.append({
            "customer_id": row["Customer ID"],
            "name": name,
            "email_domain": domain,
            "country": country,
            "active": True,
        })
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Customer branches (delivery addresses)
# ---------------------------------------------------------------------------

# Real cities (capitals of states, cantons, provinces or regions), real streets and
# real postcodes. House numbers are invented, so no address points to a real company.
# UK: a full postcode that is in use on that street (it covers one stretch of the street).
# Netherlands: full postcode; the house number is drawn from the range of that postcode.
# Ireland: Eircode routing key only, because a full Eircode identifies a single building.
ADDRESS_BOOK = {
    "United Kingdom": [
        ("London", "Oxford Street", "W1C 1JB"), ("Edinburgh", "Princes Street", "EH2 4TG"),
        ("Cardiff", "Queen Street", "CF10 2BE"), ("Belfast", "Donegall Place", "BT1 5BA"),
        ("Manchester", "Market Street", "M1 1PT"), ("Birmingham", "New Street", "B2 4DU"),
        ("Leeds", "Briggate", "LS1 6NP"), ("Bristol", "Broadmead", "BS1 3EU"),
        ("Liverpool", "Bold Street", "L1 4EU"), ("Newcastle upon Tyne", "Northumberland Street", "NE1 7AF"),
        ("Sheffield", "Fargate", "S1 2HE"), ("Nottingham", "Long Row", "NG1 6JE"),
        ("York", "Stonegate", "YO1 8AW"), ("Norwich", "Gentleman's Walk", "NR2 1NA"),
        ("Brighton", "North Street", "BN1 1RH"), ("Oxford", "Cornmarket Street", "OX1 3HL"),
        ("Cambridge", "Sidney Street", "CB2 3HX"), ("Glasgow", "Buchanan Street", "G1 3JE"),
        ("Aberdeen", "Union Street", "AB11 6BB"), ("Swansea", "Oxford Street", "SA1 3JW"),
    ],
    "Germany": [
        ("Berlin", "Friedrichstraße", "10117"), ("München", "Leopoldstraße", "80802"),
        ("Stuttgart", "Königstraße", "70173"), ("Düsseldorf", "Königsallee", "40212"),
        ("Wiesbaden", "Wilhelmstraße", "65183"), ("Mainz", "Große Bleiche", "55116"),
        ("Hannover", "Georgstraße", "30159"), ("Kiel", "Holstenstraße", "24103"),
        ("Hamburg", "Mönckebergstraße", "20095"), ("Bremen", "Obernstraße", "28195"),
        ("Schwerin", "Mecklenburgstraße", "19053"), ("Potsdam", "Brandenburger Straße", "14467"),
        ("Magdeburg", "Breiter Weg", "39104"), ("Erfurt", "Anger", "99084"),
        ("Dresden", "Prager Straße", "01069"), ("Saarbrücken", "Bahnhofstraße", "66111"),
    ],
    "Austria": [
        ("Wien", "Mariahilfer Straße", "1070"), ("Graz", "Herrengasse", "8010"),
        ("Linz", "Landstraße", "4020"), ("Salzburg", "Getreidegasse", "5020"),
        ("Innsbruck", "Maria-Theresien-Straße", "6020"), ("Klagenfurt", "Kramergasse", "9020"),
        ("Bregenz", "Kaiserstraße", "6900"), ("St. Pölten", "Kremser Gasse", "3100"),
        ("Eisenstadt", "Hauptstraße", "7000"),
    ],
    "Switzerland": [
        ("Zürich", "Bahnhofstrasse", "8001"), ("Bern", "Marktgasse", "3011"),
        ("Basel", "Freie Strasse", "4001"), ("Luzern", "Pilatusstrasse", "6003"),
        ("St. Gallen", "Multergasse", "9000"), ("Genève", "Rue du Rhône", "1204"),
        ("Lausanne", "Rue de Bourg", "1003"), ("Chur", "Bahnhofstrasse", "7000"),
        ("Aarau", "Bahnhofstrasse", "5000"),
    ],
    "France": [
        ("Paris", "Rue de Rivoli", "75001"), ("Lyon", "Rue de la République", "69002"),
        ("Marseille", "La Canebière", "13001"), ("Toulouse", "Rue d'Alsace-Lorraine", "31000"),
        ("Bordeaux", "Rue Sainte-Catherine", "33000"), ("Lille", "Rue Faidherbe", "59800"),
        ("Strasbourg", "Rue des Grandes Arcades", "67000"), ("Nantes", "Rue Crébillon", "44000"),
        ("Rennes", "Rue Le Bastard", "35000"), ("Dijon", "Rue de la Liberté", "21000"),
        ("Rouen", "Rue du Gros-Horloge", "76000"), ("Orléans", "Rue de la République", "45000"),
    ],
    "Belgium": [
        ("Bruxelles", "Rue Neuve", "1000"), ("Antwerpen", "Meir", "2000"),
        ("Gent", "Veldstraat", "9000"), ("Brugge", "Steenstraat", "8000"),
        ("Leuven", "Bondgenotenlaan", "3000"), ("Hasselt", "Hoogstraat", "3500"),
        ("Liège", "Rue Pont d'Avroy", "4000"), ("Namur", "Rue de Fer", "5000"),
        ("Mons", "Rue de la Chaussée", "7000"), ("Arlon", "Grand-Rue", "6700"),
    ],
    "Ireland": [
        ("Dublin", "Grafton Street", "D02"), ("Cork", "St Patrick's Street", "T12"),
        ("Galway", "Shop Street", "H91"), ("Limerick", "O'Connell Street", "V94"),
        ("Kilkenny", "High Street", "R95"),
    ],
    "Netherlands": [
        ("Haarlem", "Grote Houtstraat", "2011 SJ"), ("Utrecht", "Oudegracht", "3511 AD"),
        ("Den Haag", "Spuistraat", "2511 BC"), ("Groningen", "Herestraat", "9711 LC"),
        ("Arnhem", "Ketelstraat", "6811 CX"), ("Zwolle", "Diezerstraat", "8011 RC"),
        ("Maastricht", "Grote Staat", "6211 CT"), ("'s-Hertogenbosch", "Hinthamerstraat", "5211 ME"),
        ("Leeuwarden", "Nieuwestad", "8911 CJ"),
    ],
    "Spain": [
        ("Madrid", "Calle de Preciados", "28013"), ("Barcelona", "Passeig de Gràcia", "08007"),
        ("Valencia", "Calle de Colón", "46004"), ("Sevilla", "Calle Sierpes", "41004"),
        ("Vitoria-Gasteiz", "Calle Dato", "01005"), ("Zaragoza", "Calle Alfonso I", "50003"),
        ("Santiago de Compostela", "Rúa do Vilar", "15705"), ("Palma", "Passeig del Born", "07012"),
    ],
}

BRANCH_COUNT_WEIGHTS = {1: 0.5, 2: 0.35, 3: 0.15}

# Dutch postcodes cover a fixed house-number range: (first, last, step)
NL_NUMBER_RANGES = {
    "2011 SJ": (111, 131, 2), "3511 AD": (55, 91, 2), "2511 BC": (1, 71, 2),
    "9711 LC": (53, 79, 2), "6811 CX": (2, 27, 1), "8011 RC": (47, 85, 2),
    "6211 CT": (1, 45, 2), "5211 ME": (37, 59, 2), "8911 CJ": (45, 61, 2),
}


def house_number(postcode: str, draw: int) -> int:
    """Map a random draw (1-120) to a house number that fits the postcode."""
    if postcode in NL_NUMBER_RANGES:
        first, last, step = NL_NUMBER_RANGES[postcode]
        candidates = list(range(first, last + 1, step))
        return candidates[draw % len(candidates)]
    return draw


def build_postal_areas() -> pd.DataFrame:
    """One row per postcode and city of the address book (3rd normal form:
    postcode and city are stored once and referenced by the branches)."""
    rows = [{"country": country, "postal_code": postcode, "city": city}
            for country, entries in ADDRESS_BOOK.items()
            for city, _street, postcode in entries]
    areas = pd.DataFrame(rows).drop_duplicates(ignore_index=True)
    areas.insert(0, "postal_area_id", range(1, len(areas) + 1))
    return areas


def build_branches(customers: pd.DataFrame, postal_areas: pd.DataFrame,
                   seed: int) -> pd.DataFrame:
    """Create one to three delivery addresses per customer in different cities
    of the customer's country. The first one is the head office."""
    area_ids = postal_areas.set_index(["country", "postal_code", "city"])["postal_area_id"]
    rng = random.Random(seed)
    rows = []
    branch_id = 1
    for _, customer in customers.iterrows():
        country = customer["country"]
        n = rng.choices(list(BRANCH_COUNT_WEIGHTS), weights=list(BRANCH_COUNT_WEIGHTS.values()))[0]
        cities = rng.sample(ADDRESS_BOOK[country], k=min(n, len(ADDRESS_BOOK[country])))
        for i, (city, street, postcode) in enumerate(cities):
            rows.append({
                "branch_id": branch_id,
                "customer_id": customer["customer_id"],
                "name": "Hauptsitz" if i == 0 else f"Niederlassung {city}",
                "street": street,
                "house_number": house_number(postcode, rng.randint(1, 120)),
                "postal_area_id": area_ids[(country, postcode, city)],
            })
            branch_id += 1
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------
# Historical orders
# ---------------------------------------------------------------------------

def move_date(original: datetime, rng: random.Random) -> datetime:
    """Move an order date into HISTORY_START..HISTORY_END.

    A year is drawn at random; month, day and time of day are kept, so the
    seasonal pattern (Christmas business in autumn) stays intact. The date is
    then shifted by at most three days so that the weekday stays the same.
    """
    years = list(range(HISTORY_START.year, HISTORY_END.year + 1))
    while True:
        year = rng.choice(years)
        day = min(original.day, 28) if original.month == 2 else original.day
        moved = original.replace(year=year, day=day)
        shift = (original.weekday() - moved.weekday() + 3) % 7 - 3
        moved += timedelta(days=shift)
        if HISTORY_START <= moved.date() <= HISTORY_END:
            return moved


def add_working_days(start: date, days: int) -> date:
    current = start
    while days > 0:
        current += timedelta(days=1)
        if current.weekday() < 5:
            days -= 1
    return current


def pick_invoices(lines: pd.DataFrame, n: int, min_per_customer: int,
                  rng: random.Random) -> list[str]:
    """Pick n invoices: a few per customer first, the rest at random."""
    per_customer = lines.groupby("Customer ID")["Invoice"].unique()
    chosen = set()
    for customer in sorted(per_customer.index):
        invoices = sorted(per_customer[customer])
        chosen.update(rng.sample(invoices, k=min(min_per_customer, len(invoices))))
    rest = sorted(set(lines["Invoice"]) - chosen)
    chosen.update(rng.sample(rest, k=n - len(chosen)))
    return sorted(chosen)


def build_historical_orders(sales: pd.DataFrame, products: pd.DataFrame,
                            customers: pd.DataFrame, branches: pd.DataFrame,
                            n_orders: int, seed: int) -> pd.DataFrame:
    """Real invoices of the 50 customers, reduced to the 100 products,
    with prices in EUR and dates moved into the history period."""
    rng = random.Random(seed)
    lines = sales[sales["Customer ID"].isin(customers["customer_id"])
                  & sales["StockCode"].isin(products["article_number"])].copy()
    invoices = pick_invoices(lines, n_orders, MIN_ORDERS_PER_CUSTOMER, rng)
    lines = lines[lines["Invoice"].isin(invoices)]

    # The same article twice on one invoice becomes one line
    lines = (lines.groupby(["Invoice", "StockCode"], sort=False)
                  .agg(customer_id=("Customer ID", "first"),
                       invoice_date=("InvoiceDate", "first"),
                       quantity=("Quantity", "sum"),
                       price_gbp=("Price", "first"))
                  .reset_index())

    units = products.set_index("article_number")["unit"]
    branch_lists = branches.groupby("customer_id")["branch_id"].apply(list)

    headers = []
    for invoice in invoices:
        first = lines[lines["Invoice"] == invoice].iloc[0]
        customer_branches = branch_lists[first["customer_id"]]
        # The head office receives most deliveries
        others = len(customer_branches) - 1
        weights = [0.6] + [0.4 / others] * others if others else [1.0]
        order_date = move_date(first["invoice_date"].to_pydatetime(), rng)
        headers.append({
            "Invoice": invoice,
            "order_date": order_date,
            "branch_id": rng.choices(customer_branches, weights=weights)[0],
            "delivery_date": add_working_days(order_date.date(), rng.randint(2, 10)),
        })
    headers = pd.DataFrame(headers).sort_values(["order_date", "Invoice"])

    # Order numbers in the format of the ERP simulation, counted per year
    headers["year"] = headers["order_date"].dt.year
    headers["order_number"] = [
        f"ERP-{year}-{seq:06d}"
        for year, seq in zip(headers["year"], headers.groupby("year").cumcount() + 1)
    ]

    orders = headers.merge(lines, on="Invoice")
    orders["position"] = orders.groupby("order_number").cumcount() + 1
    orders["unit"] = orders["StockCode"].map(units)
    orders["unit_price"] = (orders["price_gbp"] * EUR_PER_GBP).round(2)
    orders["order_date"] = orders["order_date"].dt.strftime("%Y-%m-%d %H:%M")
    orders = orders.rename(columns={"StockCode": "article_number", "Invoice": "source_invoice"})
    # The ERP keeps customer (who orders) and branch (where it is delivered) apart
    return orders[["order_number", "order_date", "customer_id", "branch_id", "delivery_date",
                   "position", "article_number", "quantity", "unit", "unit_price",
                   "source_invoice"]]


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare master data from UCI Online Retail II")
    parser.add_argument("--raw", type=Path, default=RAW_FILE)
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR)
    parser.add_argument("--history-file", type=Path, default=HISTORY_FILE)
    parser.add_argument("--seed", type=int, default=SEED)
    args = parser.parse_args()

    if not args.raw.exists():
        raise SystemExit(f"Raw file not found: {args.raw}\n"
                         "Download it from https://archive.ics.uci.edu/dataset/502/online+retail+ii "
                         "and save it in data/raw/.")

    print(f"Reading {args.raw} ...")
    sales = clean_sales(load_raw(args.raw))
    print(f"{len(sales):,} usable sales lines")

    product_codes = select_products(sales, N_PRODUCTS, N_VARIANT_GROUPS)
    products = build_products(sales, product_codes)

    selected = select_customers(sales, product_codes, CUSTOMER_QUOTAS, MIN_INVOICES_PER_CUSTOMER)
    customers = build_customers(selected, args.seed)
    postal_areas = build_postal_areas()
    branches = build_branches(customers, postal_areas, args.seed)

    args.out_dir.mkdir(parents=True, exist_ok=True)
    products.to_csv(args.out_dir / "products.csv", index=False, encoding="utf-8")
    customers.to_csv(args.out_dir / "customers.csv", index=False, encoding="utf-8")
    postal_areas.to_csv(args.out_dir / "postal_areas.csv", index=False, encoding="utf-8")
    branches.to_csv(args.out_dir / "customer_branches.csv", index=False, encoding="utf-8")
    print(f"Written: {args.out_dir / 'products.csv'} ({len(products)} products)")
    print(f"Written: {args.out_dir / 'customers.csv'} ({len(customers)} customers)")
    print(f"Written: {args.out_dir / 'postal_areas.csv'} ({len(postal_areas)} postal areas)")
    print(f"Written: {args.out_dir / 'customer_branches.csv'} ({len(branches)} branches)")

    orders = build_historical_orders(sales, products, customers, branches,
                                     N_HISTORICAL_ORDERS, args.seed)
    args.history_file.parent.mkdir(parents=True, exist_ok=True)
    orders.to_csv(args.history_file, index=False, encoding="utf-8")
    print(f"Written: {args.history_file} ({orders['order_number'].nunique()} orders, "
          f"{len(orders)} lines)")


if __name__ == "__main__":
    main()
