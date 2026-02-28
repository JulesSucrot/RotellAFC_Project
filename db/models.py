from sqlalchemy import Column, Integer, String, Float, Date, ForeignKey, UniqueConstraint
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Country(Base):
    __tablename__ = "countries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, unique=True, nullable=False)


class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String, unique=True, nullable=False)


class Sale(Base):
    __tablename__ = "sales"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, nullable=False)
    sale_date = Column(Date, nullable=False)
    country = Column(String, nullable=False)
    product = Column(String, nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Float, nullable=False)
    total_amount = Column(Float, nullable=False)

    __table_args__ = (
        UniqueConstraint("username", "sale_date", "product", "quantity", name="uq_sale"),
    )


class FeedbackRaw(Base):
    __tablename__ = "feedback_raw"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String, nullable=False)
    feedback_date = Column(Date, nullable=False)
    campaign_id = Column(String, nullable=False)
    comment = Column(String, nullable=False)

    __table_args__ = (
        UniqueConstraint("username", "campaign_id", "feedback_date", name="uq_feedback"),
    )


class FeedbackProcessed(Base):
    __tablename__ = "feedback_processed"

    id = Column(Integer, ForeignKey("feedback_raw.id"), primary_key=True)
    sentiment = Column(String, nullable=False)
    score = Column(Float, nullable=False)
    topic = Column(String, nullable=True)
