from sqlalchemy import Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class PillBox(Base):
    """Compatibility table used by backend-ai until medication storage is unified."""

    __tablename__ = "pill_boxes"
    __table_args__ = (UniqueConstraint("user_id", "item_seq", name="uq_pill_box_user_item"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    item_seq: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
