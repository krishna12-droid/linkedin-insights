from sqlalchemy import Column, Integer, String, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.database import Base

class Page(Base):
    __tablename__ = "pages"

    id = Column(Integer, primary_key=True, index=True)
    linkedin_id = Column(String, unique=True, index=True)
    name = Column(String, index=True)
    url = Column(String, unique=True)
    profile_picture_url = Column(String, nullable=True)
    description = Column(Text, nullable=True)
    industry = Column(String, nullable=True, index=True)
    follower_count = Column(Integer, default=0)
    head_count = Column(Integer, default=0)
    website = Column(String, nullable=True)
    specialities = Column(JSON, nullable=True)

    posts = relationship("Post", back_populates="page")
    people = relationship("Person", back_populates="page")

class Post(Base):
    __tablename__ = "posts"

    id = Column(Integer, primary_key=True, index=True)
    page_id = Column(Integer, ForeignKey("pages.id"))
    content = Column(Text, nullable=True)
    likes_count = Column(Integer, default=0)
    comments_count = Column(Integer, default=0)
    post_url = Column(String, nullable=True)
    published_date = Column(String, nullable=True)

    page = relationship("Page", back_populates="posts")
    comments = relationship("Comment", back_populates="post")

class Comment(Base):
    __tablename__ = "comments"

    id = Column(Integer, primary_key=True, index=True)
    post_id = Column(Integer, ForeignKey("posts.id"))
    author_name = Column(String, nullable=True)
    content = Column(Text, nullable=True)

    post = relationship("Post", back_populates="comments")

class Person(Base):
    __tablename__ = "people"

    id = Column(Integer, primary_key=True, index=True)
    page_id = Column(Integer, ForeignKey("pages.id"))
    name = Column(String)
    profile_url = Column(String, nullable=True)
    designation = Column(String, nullable=True)

    page = relationship("Page", back_populates="people")
