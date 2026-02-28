import pandas as pd
from sqlalchemy.exc import IntegrityError
from db.database import get_session
from db.models import Sale, Country, Product


def run_sales_ingestion(csv_path: str):
    df = pd.read_csv(csv_path, parse_dates=["sale_date"])
    df["sale_date"] = df["sale_date"].dt.date

    session = get_session()

    # Populate reference tables
    for country_name in df["country"].unique():
        if not session.query(Country).filter_by(name=country_name).first():
            session.add(Country(name=country_name))

    for product_name in df["product"].unique():
        if not session.query(Product).filter_by(name=product_name).first():
            session.add(Product(name=product_name))

    session.commit()

    # Insert sales rows
    inserted = 0
    skipped = 0
    for _, row in df.iterrows():
        sale = Sale(
            username=row["username"],
            sale_date=row["sale_date"],
            country=row["country"],
            product=row["product"],
            quantity=int(row["quantity"]),
            unit_price=float(row["unit_price"]),
            total_amount=float(row["total_amount"]),
        )
        try:
            session.add(sale)
            session.flush()
            inserted += 1
        except IntegrityError:
            session.rollback()
            skipped += 1

    session.commit()
    session.close()
    print(f"[Sales] {inserted} insérées, {skipped} ignorées (doublons)")
