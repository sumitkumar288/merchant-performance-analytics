"""Build data/mcc_codes.csv: a merchant category lookup (standard MCC descriptions, simplified)."""
import csv
from pathlib import Path

GROUPS = {
    "Travel & Transport": {4111: "Commuter transport", 4112: "Passenger railways", 4121: "Taxis & rideshare",
        4131: "Bus lines", 4411: "Cruise lines", 4511: "Airlines (other)", 4722: "Travel agencies",
        4784: "Tolls & bridge fees", 7011: "Hotels & lodging (other)"},
    "Food & Grocery": {5411: "Grocery stores", 5499: "Convenience & specialty food", 5812: "Restaurants",
        5813: "Bars & nightclubs", 5814: "Fast food", 5921: "Liquor stores"},
    "Fuel & Auto": {5533: "Auto parts", 5541: "Service stations", 7531: "Auto body repair", 7538: "Auto service shops",
        7542: "Car washes", 7549: "Towing"},
    "Retail": {5045: "Computers & peripherals", 5094: "Jewellery & precious stones", 5192: "Books & periodicals",
        5193: "Florists & nursery", 5211: "Building materials", 5251: "Hardware stores", 5261: "Garden supplies",
        5300: "Wholesale clubs", 5310: "Discount stores", 5311: "Department stores", 5621: "Women's clothing",
        5651: "Family clothing", 5655: "Sports apparel", 5661: "Shoe stores", 5712: "Furniture stores",
        5719: "Home furnishings", 5722: "Household appliances", 5732: "Electronics stores", 5733: "Music stores",
        5912: "Drug stores & pharmacies", 5932: "Antique shops", 5941: "Sporting goods", 5942: "Book stores",
        5947: "Gift shops", 5970: "Art & craft supplies", 5977: "Cosmetics stores"},
    "Utilities & Telecom": {4814: "Telecom services", 4899: "Cable & streaming TV", 4900: "Utilities"},
    "Entertainment & Digital": {5815: "Digital media", 5816: "Digital games", 7801: "Online casinos",
        7802: "Horse & dog racing", 7832: "Movie theatres", 7922: "Theatre & event tickets",
        7995: "Betting & casinos", 7996: "Amusement parks"},
    "Health": {8011: "Doctors", 8021: "Dentists", 8041: "Chiropractors", 8043: "Opticians", 8049: "Podiatrists",
        8062: "Hospitals", 8099: "Medical services (other)"},
    "Financial & Professional": {4829: "Money transfer", 6300: "Insurance", 7276: "Tax preparation",
        8111: "Legal services", 8931: "Accounting"},
    "Services": {1711: "Heating & plumbing contractors", 4214: "Freight & local delivery", 7210: "Laundry services",
        7230: "Beauty & barber shops", 7349: "Cleaning services", 7393: "Security services", 9402: "Postal services"},
}
TRAVEL = "Travel & Transport"

rows = [(m, n, g) for g, d in GROUPS.items() for m, n in d.items()]
# 3000-3999 are reserved for individual airline, car-rental and hotel brands
rows += [(m, "Airlines (branded)", TRAVEL) for m in range(3000, 3351)]
rows += [(m, "Car rental (branded)", TRAVEL) for m in range(3351, 3501)]
rows += [(m, "Hotels (branded)", TRAVEL) for m in range(3501, 4000)]

out = Path(__file__).resolve().parents[1] / "data" / "mcc_codes.csv"
with out.open("w", newline="", encoding="utf-8") as f:
    w = csv.writer(f); w.writerow(["mcc", "category", "category_group"]); w.writerows(sorted(rows))
print(f"{len(rows)} codes -> {out}")
