from datetime import date
from pydantic import BaseModel, Field, field_validator

class QuoteCreate(BaseModel):
    county_id: str
    township_id: str
    village_id: str | None = None
    transaction_type_id: str
    variety_id: str
    grade_id: str
    price_fen: int = Field(ge=1, le=100000)
    quote_date: date
    description: str | None = Field(default=None, max_length=1000)

class ReviewAction(BaseModel):
    reason: str = Field(min_length=3, max_length=500)
    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value):
        value=value.strip()
        if len(value)<3: raise ValueError("reason must contain at least three non-space characters")
        return value

class SourceAttestation(BaseModel):
    source_name: str = Field(min_length=3, max_length=200)
    source_url: str | None = Field(default=None, max_length=1000)
    reason: str = Field(min_length=3, max_length=500)
    @field_validator("source_name", "reason")
    @classmethod
    def trim_nonempty(cls,value):
        value=value.strip()
        if len(value)<3: raise ValueError("must contain at least three non-space characters")
        return value

class OptionCreate(BaseModel):
    name: str = Field(min_length=1,max_length=80)
    reason: str = Field(min_length=3,max_length=500)
    @field_validator("name","reason")
    @classmethod
    def trim_option_fields(cls,value):
        value=value.strip()
        if not value: raise ValueError("field cannot be blank")
        return value

class OptionUpdate(BaseModel):
    name: str | None = Field(default=None,min_length=1,max_length=80)
    is_active: bool | None = None
    reason: str = Field(min_length=3,max_length=500)
    @field_validator("name","reason")
    @classmethod
    def trim_update_fields(cls,value):
        if value is None:return value
        value=value.strip()
        if not value: raise ValueError("field cannot be blank")
        return value

class AreaImportRow(BaseModel):
    township_code: str | None = None
    township_name: str = Field(min_length=1, max_length=100)
    village_code: str | None = None
    village_name: str = Field(min_length=1, max_length=120)
    source_name: str = Field(min_length=1, max_length=200)
    source_url: str | None = None
    verification_status: str = "pending"
    @field_validator("township_code", mode="before")
    @classmethod
    def normalize_township_code(cls, value):
        if value is None or value == "": return None
        value = str(value).strip()
        if not value.isdigit() or len(value) not in {9, 12}: raise ValueError("township_code must contain 9 or 12 digits")
        return value
    @field_validator("village_code", mode="before")
    @classmethod
    def normalize_village_code(cls, value):
        if value is None or value == "": return None
        value = str(value).strip()
        if not value.isdigit() or len(value) != 12: raise ValueError("village_code must contain 12 digits")
        return value
    @field_validator("verification_status")
    @classmethod
    def valid_status(cls, value):
        if value not in {"pending", "verified", "rejected", "revoked"}: raise ValueError("verification_status must be pending, verified, rejected or revoked")
        return value

class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=80, pattern=r"^[A-Za-z0-9_.-]+$")
    password: str = Field(min_length=6, max_length=128)

class ThreadCreate(BaseModel):
    title: str = Field(min_length=4, max_length=120)
    body: str = Field(min_length=10, max_length=2000)
    township_id: str | None = None
    variety_id: str | None = None
    @field_validator("title", "body")
    @classmethod
    def trim_thread_fields(cls, value):
        value = value.strip()
        if not value: raise ValueError("field cannot be blank")
        return value

class ReplyCreate(BaseModel):
    body: str = Field(min_length=2, max_length=1000)
    @field_validator("body")
    @classmethod
    def trim_reply(cls, value):
        value = value.strip()
        if not value: raise ValueError("reply cannot be blank")
        return value
