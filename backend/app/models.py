import uuid
from sqlalchemy import (
    Column,
    String,
    Text,
    DateTime,
    ForeignKey,
    Uuid,
    func
)
from sqlalchemy.orm import relationship
from app.database import Base

class Chat(Base):
    __tablename__ = "chats"
    id = Column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )

    repository = Column(String(255), nullable=False)
    commit_sha = Column(String(40), nullable=False)

    title = Column(
        String(255),
        nullable=False
    )
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    messages = relationship(
        "Message",
        back_populates="chat",
        cascade="all, delete-orphan"
    )

class Message(Base):
    __tablename__ = "messages"
    id = Column(
        Uuid,
        primary_key=True,
        default=uuid.uuid4
    )
    chat_id = Column(
        Uuid,
        ForeignKey("chats.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )
    role = Column(
        String(20),
        nullable=False
    )
    content = Column(
        Text,
        nullable=False
    )
    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )
    chat = relationship(
        "Chat",
        back_populates="messages"
    )