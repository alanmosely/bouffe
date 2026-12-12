"""Family ratings, weekly dinners and revision-checked assistant changes."""

import datetime
import re
import json
import secrets
from typing import Literal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ConfigDict, ValidationError, field_validator
from .access import require
from .storage import Store, enc, load, sha


class Rating(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    reaction: Literal["loved", "again", "disliked"]
    note: str = Field(default="", max_length=300)


class Profile(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=60)
    likes: list[str] = Field(default_factory=list, max_length=300)

    @field_validator("likes")
    @classmethod
    def foods(cls, values):
        if any(not v or len(v) > 150 for v in values):
            raise ValueError("Enter one food per line, up to 150 characters each")
        return list(dict.fromkeys(values))


class Person(Profile):
    ratings: dict[str, Rating] = Field(default_factory=dict, max_length=5000)

    @field_validator("ratings")
    @classmethod
    def valid_keys(cls, values):
        if any(not re.fullmatch("[0-9a-f]{16}", k) for k in values):
            raise ValueError("Invalid recipe ID")
        return values


class Dinner(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    date: str = Field(pattern=r"^\d{4}-\d\d-\d\d$")
    recipe: str | None = Field(default=None, pattern=r"^[a-f0-9]{16}$")
    note: str = Field(default="", max_length=200)
    original: int = Field(default=0, ge=0, le=9999)
    target: int = Field(default=0, ge=0, le=9999)
    batch: float = Field(default=1, ge=0.5, le=100, multiple_of=0.5)
    source: str | None = Field(default=None, max_length=20000)


class Planner(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    rev: int = Field(default=0, ge=0)
    people: list[Person] = Field(default_factory=list, max_length=30)
    meals: list[Dinner] = Field(default_factory=list, max_length=5000)

    @field_validator("people")
    @classmethod
    def names(cls, people):
        if len(set(p.name.casefold() for p in people)) != len(people):
            raise ValueError("Choose a distinct name for each person")
        return people

    @field_validator("meals")
    @classmethod
    def dinners(cls, meals):
        if len(set(m.date for m in meals)) != len(meals):
            raise ValueError("Only one dinner per date")
        for meal in meals:
            datetime.date.fromisoformat(meal.date)
            if not (meal.recipe or meal.note) or bool(meal.original) != bool(
                meal.target
            ):
                raise ValueError("Invalid meal or portions")
        return meals


def planner(c):
    row = c.execute("SELECT doc FROM planner WHERE singleton=1").fetchone()
    return (
        Planner.model_validate_json(row[0]).model_dump()
        if row
        else Planner().model_dump()
    )


def store_planner(c, state):
    doc = enc(state.model_dump())
    if len(doc) > 2000000:
        raise HTTPException(413, "Plan is too large")
    c.execute("INSERT OR REPLACE INTO planner VALUES(1,?)", (doc,))


def check_plan(c, rev):
    if planner(c)["rev"] != rev:
        raise HTTPException(
            409, "The plan changed on another device. Reload the plan and try again."
        )


class Edit(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class DinnerEdit(Edit):
    kind: Literal["dinner"]
    before: Dinner | None
    after: Dinner | None


class ProfileEdit(Edit):
    kind: Literal["profile"]
    before: Person | None
    after: Profile | None


class RatingChange(Edit):
    person: str = Field(min_length=1, max_length=60)
    before: Rating | None
    after: Rating | None


class RatingEdit(Edit):
    kind: Literal["ratings"]
    recipe: str = Field(pattern=r"^[a-f0-9]{16}$")
    changes: list[RatingChange] = Field(min_length=1, max_length=30)


def conflict(item):
    raise HTTPException(
        409, f"This {item} changed on another device. Reload to review it."
    )


def merge_edit(c, state: Planner, edit: DinnerEdit | ProfileEdit | RatingEdit):
    """Compare just the edited values, within the same transaction as the write."""
    people = {p.name: p for p in state.people}
    if isinstance(edit, RatingEdit):
        dish_info(c, edit.recipe)
        if len({x.person for x in edit.changes}) != len(edit.changes):
            raise HTTPException(422, "Rate each person once.")
        for change in edit.changes:
            person = people.get(change.person)
            if not person or person.ratings.get(edit.recipe) != change.before:
                conflict("rating or profile")
            if change.after:
                person.ratings[edit.recipe] = change.after
            else:
                person.ratings.pop(edit.recipe, None)
        return
    before, after = edit.before, edit.after
    if not before and not after:
        raise HTTPException(422, "Specify a change.")
    if isinstance(edit, DinnerEdit):
        date = (before or after).date
        if after and after.date != date:
            raise HTTPException(422, "Edit one dinner date at a time.")
        current = next((m for m in state.meals if m.date == date), None)
        if current != before:
            conflict("dinner")
        if current:
            state.meals.remove(current)
        if after:
            if (
                after.recipe
                and dish_info(c, after.recipe)["yield_text"] != after.source
            ):
                conflict("recipe yield")
            state.meals.append(after)
        return
    current = people.get(before.name) if before else None
    if before and (
        not current
        or current.likes != before.likes
        or (not after and current.ratings != before.ratings)
    ):
        conflict("profile")
    if after:
        if any(
            p is not current and p.name.casefold() == after.name.casefold()
            for p in state.people
        ):
            conflict("profile")
        if current:
            current.name, current.likes = after.name, after.likes
        else:
            state.people.append(Person(**after.model_dump()))
    else:
        state.people.remove(current)


class PlanChange(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    date: str = Field(pattern=r"^[0-9]{4}-[0-9]{2}-[0-9]{2}$")
    recipe: str | None = Field(default=None, pattern=r"^[a-f0-9]{16}$")
    note: str = Field(default="", max_length=200)
    original: int = Field(default=0, ge=0, le=9999)
    target: int = Field(default=0, ge=0, le=9999)
    batch: float = Field(default=1, ge=0.5, le=100, multiple_of=0.5)
    remove: bool = False


class PlanPatch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    week: str
    rev: int = Field(ge=0)
    changes: list[PlanChange] = Field(min_length=1, max_length=7)


class ApprovedPatch(PlanPatch):
    confirm: str = Field(pattern=r"^[0-9a-f]{64}$")


def plan_dates(week):
    try:
        start = datetime.date.fromisoformat(week)
        if start.weekday() or start.isoformat() != week:
            raise ValueError
        return [(start + datetime.timedelta(days=i)).isoformat() for i in range(7)]
    except (ValueError, OverflowError):
        raise HTTPException(422, "Use the Monday of the week in YYYY-MM-DD format.")


def dish_info(c, key):
    d = load(c, key)
    rec = d["candidate"]["recipe"]
    if d["status"] != "saved" or not rec:
        raise HTTPException(422, "Choose a saved recipe.")
    return dict(
        title=rec["title"], recipe_rev=d["rev"], yield_text=rec.get("yield") or None
    )


def describe_dinner(c, meal):
    if meal and meal["recipe"]:
        return {**meal, **dish_info(c, meal["recipe"])}
    return meal


def plan_changes(store: Store, patch, apply=False):
    days = plan_dates(patch.week)
    with store.db() as c:
        c.execute("BEGIN IMMEDIATE" if apply else "BEGIN")
        check_plan(c, patch.rev)
        state = planner(c)
        menu = {m["date"]: m for m in state["meals"]}
        diff = {}
        for item in patch.changes:
            date = item.date
            if date not in days or date in diff:
                raise HTTPException(
                    422, "Specify each day once within the selected week."
                )
            old = menu.get(date)
            if item.remove:
                if item.model_fields_set != {"date", "remove"} or not old:
                    raise HTTPException(
                        422, "Remove an existing dinner using only date and remove."
                    )
                del menu[date]
            else:
                if not item.recipe and (
                    not item.note or item.original or item.target or item.batch != 1
                ):
                    raise HTTPException(
                        422, "A write-in dinner needs a note and no scaling."
                    )
                if bool(item.original) != bool(item.target) or (
                    item.original and item.batch != 1
                ):
                    raise HTTPException(
                        422, "Use original and target together, or a batch multiplier."
                    )
                source = (
                    dish_info(c, item.recipe)["yield_text"] if item.recipe else None
                )
                menu[date] = Dinner(
                    **item.model_dump(exclude={"remove"}), source=source
                ).model_dump()
            diff[date] = dict(
                before=describe_dinner(c, old), after=describe_dinner(c, menu.get(date))
            )
        if len(menu) > 5000:
            raise HTTPException(422, "Too many planned dinners.")
        result = dict(week=patch.week, rev=patch.rev, changes=diff)
        digest = sha(json.dumps(result, sort_keys=True).encode())
        if not apply:
            return dict(**result, applied=False, confirm=digest)
        if not secrets.compare_digest(patch.confirm, digest):
            raise HTTPException(
                409, "The changes or recipes differ from the preview. Preview again."
            )
        state.update(rev=patch.rev + 1, meals=list(menu.values()))
        store_planner(c, Planner.model_validate(state))
        result.update(rev=state["rev"], applied=True)
        return result


def register(app: FastAPI, store: Store):
    db = store.db

    @app.get("/api/planner")
    def planner_read():
        with db() as c:
            return planner(c)

    @app.patch("/api/planner")
    def planner_edit(edit: DinnerEdit | ProfileEdit | RatingEdit):
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            state = Planner.model_validate(planner(c))
            merge_edit(c, state, edit)
            state.rev += 1
            try:
                state = Planner.model_validate(state.model_dump())
            except ValidationError:
                raise HTTPException(422, "Check meal dates, portions and plan limits.")
            store_planner(c, state)
            return state

    @app.put("/api/planner")
    def planner_write(state: Planner):
        with db() as c:
            c.execute("BEGIN IMMEDIATE")
            check_plan(c, state.rev)
            if any(p["ratings"] for p in planner(c)["people"]) and any(
                "ratings" not in p.model_fields_set for p in state.people
            ):
                raise HTTPException(
                    409, "Refresh Bouffe to keep family ratings before editing."
                )
            for key in {m.recipe for m in state.meals if m.recipe} | {
                k for person in state.people for k in person.ratings
            }:
                d = load(c, key)
                require(d["status"] == "saved" and bool(d["candidate"]["recipe"]))
            state.rev += 1
            store_planner(c, state)
            return state

    @app.get("/api/v1/plan")
    def read_week(week: str, family: bool = False):
        days = plan_dates(week)
        with db() as c:
            c.execute("BEGIN")
            state = planner(c)
            menu = {m["date"]: m for m in state["meals"]}
            result = dict(
                week=week,
                rev=state["rev"],
                days={day: describe_dinner(c, menu.get(day)) for day in days},
            )
            if family:
                result["people"] = state["people"]
                result["rated_recipes"] = {
                    k: dish_info(c, k)["title"]
                    for k in sorted(
                        {key for p in state["people"] for key in p["ratings"]}
                    )
                }
            return result

    @app.post("/api/v1/plan/preview")
    def preview_plan(patch: PlanPatch):
        return plan_changes(store, patch)

    @app.post("/api/v1/plan/apply")
    def apply_plan(patch: ApprovedPatch):
        return plan_changes(store, patch, apply=True)
