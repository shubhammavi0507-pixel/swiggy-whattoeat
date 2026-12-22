"""Deterministic extraction from text. Unknown values stay absent."""

import re
import unicodedata
from decimal import Decimal
from functools import lru_cache

from . import vocabulary as v
from .models import HardConstraints, Intent, SoftPreferences

LEFT = r"(?<![\w\u0900-\u0963])"
RIGHT = r"(?![\w\u0900-\u0963])"
WORD_NUMBERS = {
    "one": 1,
    "ek": 1,
    "एक": 1,
    "two": 2,
    "do": 2,
    "दो": 2,
    "three": 3,
    "teen": 3,
    "तीन": 3,
    "four": 4,
    "char": 4,
    "chaar": 4,
    "चार": 4,
    "five": 5,
    "paanch": 5,
    "panch": 5,
    "पांच": 5,
    "पाँच": 5,
    "six": 6,
    "chhe": 6,
    "छह": 6,
    "seven": 7,
    "सात": 7,
    "eight": 8,
    "आठ": 8,
    "nine": 9,
    "नौ": 9,
    "ten": 10,
    "दस": 10,
    "fifteen": 15,
    "पंद्रह": 15,
    "twenty": 20,
    "बीस": 20,
    "thirty": 30,
    "तीस": 30,
    "forty": 40,
    "चालीस": 40,
    "fifty": 50,
    "पचास": 50,
    "sixty": 60,
    "साठ": 60,
    "eighty": 80,
    "अस्सी": 80,
    "hundred": 100,
    "sau": 100,
    "सौ": 100,
    "one hundred": 100,
    "ek sau": 100,
    "एक सौ": 100,
    "one fifty": 150,
    "डेढ़ सौ": 150,
    "two hundred": 200,
    "दो सौ": 200,
    "four hundred": 400,
    "चार सौ": 400,
}
NUMBER = (
    r"(?:\d+(?:\.\d+)?|" + "|".join(sorted(WORD_NUMBERS, key=len, reverse=True)) + ")"
)
CURRENCY = r"(?:₹|rs\.?|inr|rupees?|rupay[ae]?|rupaiye|रुपये|रुपया|रुपए|रु|bucks?)"
BOUND = r"(?:under|below|less than|no more than|within|up to|upto|at most|max(?:imum)?|budget(?: of| is)?|बजट|अधिकतम)"
TIME = r"(?:minutes?|mins?|मिनट|ghante?|hours?|hrs?|घंटे|घंटा)"
GROUP = r"(?:people|persons?|friends|students?|pax|log|logon|लोगों|लोग|दोस्त)"
DELIVERY = re.compile(
    LEFT
    + rf"(?P<bound>{BOUND}\s+)?(?P<n>{NUMBER})\s*(?P<unit>{TIME})(?:\s*(?:se kam|से कम))?"
    + RIGHT
)
PARTY = re.compile(
    LEFT
    + rf"(?:(?:group of|party of|for|हम|hum)\s+(?P<before>{NUMBER})(?!\s*(?:{CURRENCY}|{TIME}|grams?|kg|g){RIGHT})(?:\s+{GROUP})?|(?P<after>{NUMBER})\s+(?:{GROUP}|of us))"
    + RIGHT
)
MONEY = re.compile(
    LEFT
    + rf"(?:(?P<bound>{BOUND})\s*[:=]?\s*)?(?P<currency>{CURRENCY})?\s*(?P<n>{NUMBER})\s*(?P<suffix>{CURRENCY}|tak|तक|ke andar|के अंदर|per person|per head|each|प्रति व्यक्ति)?(?:\s*(?:se kam|से कम))?"
    + RIGHT
)


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).lower()
    text = "".join(str(unicodedata.decimal(c)) if c.isdecimal() else c for c in text)
    return re.sub(r"\s+", " ", re.sub(r"(?<=\d),(?=\d{3}\b)", "", text)).strip()


def quantity(s: str) -> Decimal:
    return Decimal(WORD_NUMBERS[s]) if s in WORD_NUMBERS else Decimal(s)


def strict(text: str) -> bool:
    return bool(re.search("under|below|less than|se kam|से कम", text))


def numbers(q: str, issues: list[str]) -> tuple[int | None, int | None, int | None]:
    budgets: set[int] = set()
    times: set[int] = set()
    groups: set[int] = set()

    def delivery(m: re.Match[str]) -> str:
        n = quantity(m["n"]) * (1 if m["unit"].startswith(("min", "मिनट")) else 60)
        if n != int(n) or not 1 <= n - int(strict(m[0])) <= 180:
            issues.append("time")
        else:
            times.add(int(n) - int(strict(m[0])))
        return " "

    def group(m: re.Match[str]) -> str:
        if m["before"] and re.match(rf"\s+{INGREDIENT}{RIGHT}", m.string[m.end() :]):
            return m[0]
        n = quantity(m["before"] or m["after"])
        if n != int(n) or not 1 <= n <= 100:
            issues.append("group")
        else:
            groups.add(int(n))
        return " "

    if re.search(r"(?:^|[\s₹])-\s*\d", q):
        issues.append("budget")
    q = re.sub(r"\bhalf (?:an )?hour\b|आधा घंटा|aadha ghanta", "30 minutes", q)
    q = DELIVERY.sub(delivery, q)
    q = PARTY.sub(group, q)
    if re.search(r"[$€£]|\b(?:usd|dollars?|euros?)\b", q):
        issues.append("currency")
    for match in MONEY.finditer(q):
        if not (match["bound"] or match["currency"] or match["suffix"]):
            continue
        if re.match(
            r"\s*(?:g\b|grams?|kcal|calories|kg\b|percent|%)", q[match.end() :]
        ):
            continue
        if re.match(r"\s+(?:or|ya|या)\s+\d", q[match.end() :]):
            issues.append("budget")
            continue
        amount = quantity(match["n"])
        if len(match["n"].partition(".")[2]) > 2 or not 0 < amount <= 100000:
            issues.append("budget")
        else:
            budgets.add(int(amount * 100) - int(strict(match[0])))
    if (
        not budgets
        and re.search(r"₹|\bbudget\b|बजट", q)
        and not re.search(r"\bno budget|budget friendly|on a budget|no limit", q)
    ):
        issues.append("budget")
    return (
        unique(budgets, "budget", issues),
        unique(times, "time", issues),
        unique(groups, "group", issues),
    )


def unique[T](values: set[T], field: str, issues: list[str]) -> T | None:
    if len(values) > 1:
        issues.append(field)
    return next(iter(values)) if len(values) == 1 else None


@lru_cache(maxsize=20)
def pattern(entries: tuple[tuple[str, str], ...]) -> re.Pattern[str]:
    return re.compile(
        LEFT
        + "(?:"
        + "|".join(f"(?P<t{i}>{expr})" for i, (_, expr) in enumerate(entries))
        + ")"
        + RIGHT
    )


def terms(q: str, lexicon: dict[str, str]) -> list[str]:
    keys = list(lexicon)
    hits = pattern(tuple(lexicon.items())).finditer(q)
    return list(dict.fromkeys(keys[int(m.lastgroup[1:])] for m in hits if m.lastgroup))


def erase(q: str, lexicon: dict[str, str]) -> str:
    return pattern(tuple(lexicon.items())).sub(" ", q)


INGREDIENTS = {
    **v.ALLERGENS,
    **{k: re.escape(k) + r"s?" + ("|" + a if a else "") for k, a in v.FOODS.items()},
}
INGREDIENTS["sandwich"] = r"sandwich(?:es)?"
INGREDIENTS["non-veg"] = v.DIETS["non-vegetarian"]
ALLERGY = (
    r"(?:allergic to|allergy to|allergies?[: ]*|allergy[: ]*|intolerant to|एलर्जी[: ]*)"
)
NEGATIVE = (
    r"(?:no|without|avoid|exclude|skip|don't want|do not want|bina|बिना|मत डालना)"
)
JOIN = r"(?:,\s*(?:(?:and|or)\s+)?|(?:and|or|aur|ya|और|या|व)\s+)"
INGREDIENT = r"(?:" + "|".join(INGREDIENTS.values()) + ")"
LIST = rf"{INGREDIENT}{RIGHT}(?:\s*{JOIN}{INGREDIENT}{RIGHT})*"
BEFORE = re.compile(
    LEFT + rf"(?P<cue>{ALLERGY}|{NEGATIVE})\s*(?:any |the )?(?P<list>{LIST})"
)
AFTER = re.compile(
    LEFT
    + rf"(?P<list>{LIST})\s*(?P<cue>(?:(?:se|से)\s+)?(?:allergy|allergies|intolerance|एलर्जी)|[- ]?free|nahi(?:n)?|mat dena|नहीं|के बिना|ke bina)"
    + RIGHT
)


def restrictions(q: str, issues: list[str]) -> tuple[str, list[str], list[str]]:
    excluded: list[str] = []
    allergens: list[str] = []

    def collect(m: re.Match[str]) -> str:
        tail = re.match(r"\s+(?:and|or|aur|या|और)\s+(.+)", m.string[m.end() :])
        if tail and not (
            re.match(rf"(?:{NEGATIVE}|{ALLERGY}|{BOUND}|want|need|i|₹|\d+)", tail[1])
            or any(
                pattern(tuple(lexicon.items())).match(tail[1])
                for lexicon in (v.DIETS, v.TASTES, v.MEALS, v.NUTRITION)
            )
        ):
            issues.append("exclusion")
        names = terms(m["list"], INGREDIENTS)
        allergy = bool(re.search("allerg|intoleran|एलर्जी", m["cue"]))
        for name in names:
            target = (
                allergens
                if allergy
                or (name in v.ALLERGENS and ("free" in m["cue"] or name not in v.FOODS))
                else excluded
            )
            if name not in target:
                target.append(name)
        return " "

    # Protect non-food negations from the ingredient parser.
    q = re.sub(
        r"\b(?:no allerg(?:ies|y)|no restrictions|no budget limit|no preference|no limit)\b",
        " ",
        q,
    )
    q = q.replace("no more than", "at most")
    q = re.sub(r"\begg[ -]?less\b", "without egg", q)
    q = re.sub(r"\bno spicy\b", "mild", q)
    if re.search(r"\b(?:halal|kosher|not veg(?:an|etarian)?|not non[ -]?veg)\b", q):
        issues.append("diet")
    q = BEFORE.sub(collect, q)
    q = AFTER.sub(collect, q)
    if re.search("allerg|एलर्जी|intoleran", q):
        issues.append("allergy")
    elif re.search(LEFT + NEGATIVE + RIGHT + r"|\bfree\b|nahi\b|नहीं", q):
        issues.append("exclusion")
    return q, excluded, allergens


QUESTIONS = {
    "budget": "What is your maximum budget in rupees?",
    "time": "What is your delivery limit in minutes (1–180)?",
    "group": "How many people are eating?",
    "currency": "What is your budget in Indian rupees?",
    "allergy": "Which ingredients are you allergic to?",
    "exclusion": "Which food or ingredient must be left out?",
    "diet": "Which dietary restriction should I use?",
    "food": "Which food should I include or exclude?",
    "scope": "Is that budget for the group or per person?",
}


def parse(text: str) -> Intent:
    q = normalize(text)
    issues: list[str] = []
    budget, minutes, size = numbers(q, issues)
    q, excluded, allergens = restrictions(q, issues)
    diets = set(terms(q, v.DIETS))
    if "non-veg" in excluded:
        diets.add("vegetarian")
    if diets == {"vegetarian", "vegan"}:
        diets.discard("vegetarian")
    diet = unique(diets, "diet", issues)
    tastes = terms(q, v.TASTES)
    hunger = terms(q, v.HUNGER)
    meals = terms(q, v.MEALS)
    cuisines = terms(q, v.CUISINES)
    nutrition = terms(q, v.NUTRITION)
    foods = terms(erase(erase(q, v.NUTRITION), v.TASTES), INGREDIENTS)
    foods = [f for f in foods if f != "non-veg"]
    if set(foods) & (set(excluded) | set(allergens)):
        issues.append("food")
    if diet in ("vegetarian", "vegan", "jain") and set(foods) & {
        "meat",
        "beef",
        "chicken",
        "mutton",
        "egg",
        "fish",
        "prawn",
        "pork",
        "shrimp",
    }:
        issues.append("diet")
    each = bool(
        re.search(r"\b(?:each|per (?:head|person)|per student)\b|प्रति व्यक्ति", q)
    )
    total = bool(re.search(r"\b(?:total|altogether|combined)\b|कुल", q))
    if each and total and budget is not None:
        issues.append("scope")
    hard = HardConstraints.model_validate(
        {
            "budget_paise": budget,
            "budget_scope": (
                "per_person"
                if each and not total
                else "total"
                if total and not each
                else None
            )
            if budget is not None
            else None,
            "diet": diet,
            "excluded_foods": excluded,
            "allergens": allergens,
            "max_delivery_minutes": minutes,
            "group_size": size,
        }
    )
    soft = SoftPreferences.model_validate(
        {
            "tastes": tastes,
            "hunger": hunger[0] if len(hunger) == 1 else None,
            "meal_type": meals[0] if len(meals) == 1 else None,
            "cuisines": cuisines,
            "nutrition": nutrition,
            "foods": foods,
        }
    )
    return Intent(
        hard_constraints=hard,
        soft_preferences=soft,
        clarification_question=QUESTIONS[issues[0]] if issues else None,
    )
