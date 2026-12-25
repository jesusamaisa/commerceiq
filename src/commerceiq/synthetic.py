"""Generate a small dataset with the same files, columns and quirks as the real sources.

The real files cannot be redistributed, so tests and CI run on this one. The numbers mean
nothing; the planted quirks (overlapping sheets, repeated reviews, reversed orders, split
carts) are what the pipeline has to handle.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from commerceiq.ingest import OLIST_FILES

STATES = {"SP": (-23.5, -46.6), "RJ": (-22.9, -43.2), "MG": (-19.9, -43.9), "BA": (-12.9, -38.5)}
CATEGORIES = {"beleza_saude": "health_beauty", "brinquedos": "toys", "bebes": "baby"}


def _olist(rng: np.random.Generator, orders: int) -> dict[str, pd.DataFrame]:
    """Build the nine Olist tables."""
    zips = pd.DataFrame(
        [(f"{10 + i:02d}{j:03d}", s) for i, s in enumerate(STATES) for j in range(10)],
        columns=["zip", "state"],
    )
    points = zips.loc[zips.index.repeat(3)].reset_index(drop=True)
    centre = np.array([STATES[s] for s in points["state"]])
    geolocation = pd.DataFrame(
        {
            "geolocation_zip_code_prefix": points["zip"],
            "geolocation_lat": centre[:, 0] + rng.normal(0, 0.05, len(points)),
            "geolocation_lng": centre[:, 1] + rng.normal(0, 0.05, len(points)),
            "geolocation_city": "cidade",
            "geolocation_state": points["state"],
        }
    )
    sellers = zips.sample(20, random_state=1).reset_index(drop=True)
    products = pd.DataFrame(
        {
            "product_id": [f"p{i:03d}" for i in range(60)],
            "product_category_name": rng.choice([*CATEGORIES, None], 60, p=[0.4, 0.3, 0.25, 0.05]),
            "product_name_lenght": 40,
            "product_description_lenght": 500,
            "product_photos_qty": 2,
            "product_weight_g": rng.integers(100, 9000, 60),
            "product_length_cm": 20,
            "product_height_cm": 10,
            "product_width_cm": 15,
        }
    )
    days = pd.date_range("2017-01-05", "2018-08-21", freq="D")
    weight = np.linspace(1, 3, len(days)) * np.where(days.dayofweek >= 5, 0.7, 1.0)
    bought = pd.Series(rng.choice(days, orders, p=weight / weight.sum())).sort_values()
    bought = bought.reset_index(drop=True) + pd.to_timedelta(rng.integers(0, 86400, orders), "s")
    people = rng.integers(0, int(orders * 0.95), orders)
    home = zips.iloc[people % len(zips)].reset_index(drop=True)
    status = rng.choice(["delivered", "shipped", "canceled"], orders, p=[0.97, 0.02, 0.01])
    delivered = bought + pd.to_timedelta(rng.gamma(4, 3, orders) + 1, "D")
    late = delivered > bought.dt.normalize() + pd.Timedelta(days=24)
    id_ = [f"o{i:05d}" for i in range(orders)]
    order_table = pd.DataFrame(
        {
            "order_id": id_,
            "customer_id": [f"c{i:05d}" for i in range(orders)],
            "order_status": status,
            "order_purchase_timestamp": bought,
            "order_approved_at": bought + pd.Timedelta(hours=1),
            "order_delivered_carrier_date": bought + pd.Timedelta(hours=20),
            "order_delivered_customer_date": delivered.where(status == "delivered"),
            "order_estimated_delivery_date": bought.dt.normalize() + pd.Timedelta(days=24),
        }
    ).round({"order_delivered_customer_date": 0})
    for column in order_table.columns[3:]:
        order_table[column] = order_table[column].dt.floor("s")
    customers = pd.DataFrame(
        {
            "customer_id": order_table["customer_id"],
            "customer_unique_id": [f"u{p:05d}" for p in people],
            "customer_zip_code_prefix": home["zip"],
            "customer_city": "cidade",
            "customer_state": home["state"],
        }
    )
    lines = np.repeat(np.arange(orders), rng.choice([1, 2], orders, p=[0.85, 0.15]))
    items = pd.DataFrame(
        {
            "order_id": np.array(id_)[lines],
            "order_item_id": pd.Series(lines).groupby(lines).cumcount() + 1,
            "product_id": rng.choice(products["product_id"], len(lines)),
            "seller_id": [f"s{i:02d}" for i in rng.integers(0, 20, len(lines))],
            "shipping_limit_date": bought.to_numpy()[lines],
            "price": rng.gamma(2, 60, len(lines)).round(2) + 5,
            "freight_value": rng.gamma(4, 5, len(lines)).round(2),
        }
    )
    totals = items.assign(t=items["price"] + items["freight_value"]).groupby("order_id")["t"].sum()
    payments = pd.DataFrame(
        {
            "order_id": totals.index,
            "payment_sequential": 1,
            "payment_type": rng.choice(["credit_card", "boleto"], len(totals), p=[0.8, 0.2]),
            "payment_installments": rng.integers(1, 11, len(totals)),
            "payment_value": totals.round(2).to_numpy(),
        }
    )
    score = np.clip(np.round(rng.normal(4.4, 0.8, orders) - 2.0 * late), 1, 5).astype(int)
    reviews = pd.DataFrame(
        {
            "review_id": [f"r{i:05d}" for i in range(orders)],
            "order_id": id_,
            "review_score": score,
            "review_comment_title": None,
            # Line breaks and quotes inside a field are common in the real file.
            "review_comment_message": rng.choice([None, 'muito "bom"\r\nobrigado'], orders),
            "review_creation_date": bought.dt.normalize() + pd.Timedelta(days=20),
            "review_answer_timestamp": bought.dt.normalize() + pd.Timedelta(days=22),
        }
    )
    second = reviews.head(20).assign(
        review_id=[f"x{i:05d}" for i in range(20)],
        review_score=1,
        review_answer_timestamp=lambda f: f["review_answer_timestamp"] + pd.Timedelta(days=5),
    )
    return {
        "customers": customers,
        "orders": order_table,
        "order_items": items,
        "order_payments": payments,
        "order_reviews": pd.concat([reviews, second]),
        "products": products,
        "sellers": pd.DataFrame(
            {
                "seller_id": [f"s{i:02d}" for i in range(20)],
                "seller_zip_code_prefix": sellers["zip"],
                "seller_city": "cidade",
                "seller_state": sellers["state"],
            }
        ),
        "geolocation": geolocation,
        "category_translation": pd.DataFrame(
            CATEGORIES.items(),
            columns=["product_category_name", "product_category_name_english"],
        ),
    }


def _online_retail(rng: np.random.Generator, customers: int) -> pd.DataFrame:
    """Build Online Retail II lines for customers who buy at their own pace and then stop."""
    start, end = pd.Timestamp("2009-12-01 09:00"), pd.Timestamp("2011-12-09 12:00")
    span = (end - start).days
    rows, invoice = [], 489000
    for customer in range(customers):
        day = rng.uniform(0, span * 0.8)
        pace, leave = rng.gamma(2, 30), rng.beta(1, 8)
        country = "United Kingdom" if rng.random() < 0.9 else "France"
        while day < span:
            when = (start + pd.Timedelta(days=day)).floor("min")
            invoice += 1
            for product in rng.choice(50, rng.integers(1, 6), replace=False):
                quantity, price = int(rng.integers(1, 25)), round(float(rng.gamma(2, 2)) + 0.5, 2)
                line = [f"{20000 + product}", f"PRODUCT {product}", quantity, when, price]
                rows.append([str(invoice), *line, 12000 + customer, country])
                if rng.random() < 0.02:
                    line[2], line[3] = -quantity, when + pd.Timedelta(days=int(rng.integers(0, 60)))
                    rows.append([f"C{invoice}", *line, 12000 + customer, country])
            if rng.random() < leave:
                break
            day += rng.exponential(pace) + 0.01
    when = start + pd.Timedelta(days=40)
    rows += [
        ["480001", "POST", "POSTAGE", 1, when, 18.0, 12000, "United Kingdom"],
        ["480002", "20001", "damaged", -5, when, 0.0, np.nan, "United Kingdom"],
        ["A480003", "B", "Adjust bad debt", 1, when, -100.0, np.nan, "United Kingdom"],
    ]
    columns = [
        *("Invoice", "StockCode", "Description", "Quantity", "InvoiceDate", "Price"),
        *("Customer ID", "Country"),
    ]
    frame = pd.DataFrame(rows, columns=columns)
    frame = frame[frame["InvoiceDate"] <= end]
    first = frame[frame["InvoiceDate"] < "2010-12-10"].assign(Sheet=1)
    second = frame[frame["InvoiceDate"] >= "2010-12-01"].assign(Sheet=2)
    return pd.concat([first, second], ignore_index=True)


def write_dataset(folder: Path, orders: int = 6000, customers: int = 900, seed: int = 7) -> None:
    """Write all files below `folder`, laid out like `data/raw`."""
    rng = np.random.default_rng(seed)
    (folder / "olist").mkdir(parents=True, exist_ok=True)
    (folder / "online_retail_ii").mkdir(parents=True, exist_ok=True)
    for table, frame in _olist(rng, orders).items():
        frame.to_csv(folder / "olist" / OLIST_FILES[table], index=False)
    _online_retail(rng, customers).to_csv(
        folder / "online_retail_ii" / "online_retail_II.csv", index=False
    )
