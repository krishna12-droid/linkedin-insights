from pydantic import BaseModel, Field
from typing import List, Optional, Any

class PageIdRequest(BaseModel):
    page_id: str = Field(..., description="The Page ID or URL to update/fetch", example="google")

class PageListRequest(BaseModel):
    page_ids: List[str] = Field(..., description="List of Page IDs to fetch", example=["google", "openai"])

class CommentBase(BaseModel):
    author_name: str = Field(..., description="Name of the comment author", example="Jane Doe")
    content: str = Field(..., description="Content of the comment", example="Great insights!")

class Comment(CommentBase):
    id: int = Field(..., description="Internal DB ID of the comment")
    post_id: int = Field(..., description="ID of the post this comment belongs to")
    
    class Config:
        from_attributes = True

class PostBase(BaseModel):
    content: Optional[str] = Field(None, description="Text content of the post", example="Excited to announce our new product...")
    likes_count: int = Field(0, description="Number of likes", example=150)
    comments_count: int = Field(0, description="Number of comments", example=12)
    post_url: Optional[str] = Field(None, description="Direct URL to the post", example="https://linkedin.com/feed/update/...")
    published_date: Optional[str] = Field(None, description="Date the post was published", example="2023-10-27")

class PostCreate(PostBase):
    pass

class Post(PostBase):
    id: int = Field(..., description="Internal DB ID of the post")
    page_id: int = Field(..., description="ID of the Page this post belongs to")
    comments: List[Comment] = Field([], description="List of comments on this post")

    class Config:
        from_attributes = True

class PersonBase(BaseModel):
    name: str = Field(..., description="Name of the person", example="John Smith")
    profile_url: Optional[str] = Field(None, description="LinkedIn profile URL", example="https://linkedin.com/in/johnsmith")
    designation: Optional[str] = Field(None, description="Job title/Designation", example="Software Engineer")

class PersonCreate(PersonBase):
    pass

class Person(PersonBase):
    id: int = Field(..., description="Internal DB ID of the person")
    page_id: int = Field(..., description="ID of the Page the person works at")
    
    class Config:
        from_attributes = True

class PageBase(BaseModel):
    linkedin_id: str = Field(..., description="The unique Page ID (slug)", example="deepsolv")
    name: str = Field(..., description="Display name of the company/page", example="DeepSolv")
    url: str = Field(..., description="Full LinkedIn URL", example="https://www.linkedin.com/company/deepsolv")
    profile_picture_url: Optional[str] = Field(None, description="URL of the profile logo (could be local or remote)", example="https://storage.googleapis.com/...")
    description: Optional[str] = Field(None, description="About section or description", example="DeepSolv is a leading AI company...")
    industry: Optional[str] = Field(None, description="Industry sector", example="Information Technology")
    follower_count: int = Field(0, description="Total number of followers", example=5000)
    head_count: int = Field(0, description="Number of employees on LinkedIn", example=50)
    website: Optional[str] = Field(None, description="External website URL", example="https://deepsolv.com")
    specialities: Optional[List[str]] = Field([], description="List of specialities", example=["AI", "Machine Learning"])

class PageCreate(PageBase):
    pass

class Page(PageBase):
    id: int = Field(..., description="Internal DB ID of the page")
    posts: List[Post] = Field([], description="Recent posts from the page")
    people: List[Person] = Field([], description="List of people working at the company")

    class Config:
        orm_mode = True
