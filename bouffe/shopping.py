"""Shared shopping list with revision checks for weekly updates."""

import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ConfigDict, field_validator
from .access import require
from .storage import Store, enc, load
from .planning import check_plan


class ShoppingItem(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, strict=True)
    id: str = Field(pattern=r"^[A-Za-z0-9_-]{1,64}$")
    text: str = Field(min_length=1, max_length=20000)
    done: bool = False
    recipe: str | None = Field(default=None, pattern=r"^[a-f0-9]{16}$")
    portion: str = Field(default="", max_length=200)


class ShoppingList(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    rev: int = Field(ge=0, default=0)
    items: list[ShoppingItem] = Field(default_factory=list, max_length=3000)

    @field_validator("items")
    @classmethod
    def unique_items(cls, items):
        if len({i.id for i in items}) != len(items):
            raise ValueError("Shopping item IDs must be unique")
        return items


def shopping(c):
    row = c.execute("SELECT doc FROM shopping WHERE singleton=1").fetchone()
    return json.loads(row[0]) if row else ShoppingList().model_dump()


def store_shopping(c, state):
    doc = enc(state.model_dump())
    if len(doc) > 2000000:
        raise HTTPException(413, "Shopping list is too large")
    c.execute("INSERT OR REPLACE INTO shopping VALUES(1,?)", (doc,))


def register(app: FastAPI, store: Store):
    db = store.db

    @app.get("/api/shopping")
    def shopping_read():
        with db() as c:
            return shopping(c)

    @app.put("/api/shopping")
    def shopping_write(state: ShoppingList, plan_rev: int | None = None):
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            if plan_rev is not None:
                check_plan(c, plan_rev)
            if shopping(c)["rev"] != state.rev:
                raise HTTPException(
                    409,
                    "The list changed on another device. Review the latest list and try again.",
                )
            for key in {i.recipe for i in state.items if i.recipe}:
                require(load(c, key)["status"] == "saved")
            state.rev += 1
            store_shopping(c, state)
            return state
