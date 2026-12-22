"""Stable fictional menu. All nutritional estimates are illustrative."""

from datetime import UTC, datetime
from pathlib import Path
from uuid import NAMESPACE_URL, UUID, uuid5

from .models import Campus, Catalogue, Coupon, Dish, Item, Restaurant, Rule, Window


def key(name: str) -> UUID:
    return uuid5(NAMESPACE_URL, "whattoeat/demo/v1/" + name)


LOCATIONS = [
    ("Nila Institute of Technology", "Bengaluru"),
    ("Sahyadri Vale College", "Pune"),
    ("Marina Grove University", "Chennai"),
]
DIETS = {"P": "vegan", "V": "vegetarian", "N": "non-vegetarian"}
# Rotate complete combinations, keeping all three meal slots distinct.
SIDES = ("Seasonal fruit", "Cucumber salad", "Dal and rice")
WEEK = [
    ("Idli with chutney", "Rajma and rice", "Chapati with aloo gobi"),
    ("Vegetable poha", "Sambar and rice", "Egg curry with roti"),
    ("Masala dosa", "Kadhi and jeera rice", "Chole with chapati"),
    ("Upma with chutney", "Dal and vegetable pulao", "Chicken curry and rice"),
    ("Aloo paratha", "Curd rice and beans", "Vegetable khichdi"),
    ("Pongal with sambar", "Paneer rice bowl", "Egg masala and rice"),
    ("Puri and bhaji", "Vegetable biryani", "Dal fry with chapati"),
]


def fixtures() -> Catalogue:
    campuses = [Campus(id=key(city), name=name, city=city) for name, city in LOCATIONS]
    rule = Rule(id=key("pricing"), version="demo-v2", tax_bps=500, platform_paise=300)
    stores: list[Restaurant] = []
    dishes: list[Dish] = []
    coupons: list[Coupon] = []
    for line in Path(__file__).with_name("synthetic.txt").read_text().splitlines():
        if not line or line.startswith("#"):
            continue
        if line.startswith("@"):
            location, name, cuisine = line[1:].split("|")
            index = len(stores)
            store = Restaurant(
                id=key(name),
                campus_id=campuses[int(location)].id,
                name=name,
                cuisine=cuisine,
                rule_id=rule.id,
                delivery_paise=[800, 1200, 1500, 1000][index % 4],
                rating_tenths=[44, 42, 47, 39, 45, 43, 41][index % 7],
            )
            stores.append(store)
            for code, minimum, discount in [
                ("CAMPUS10", 8000, 1000),
                ("HOSTEL20", 13000, 2000),
            ]:
                coupons.append(
                    Coupon(
                        id=key(name + code),
                        restaurant_id=store.id,
                        code=code,
                        minimum_paise=minimum,
                        discount_paise=discount,
                        starts_at=datetime(2025, 1, 1, tzinfo=UTC),
                        ends_at=datetime(2036, 1, 1, tzinfo=UTC),
                    )
                )
            continue
        dish, paise, weight, kcal, protein, taste, diet = line.rsplit(" ", 6)
        grams = int(weight)
        dishes.append(
            Dish.model_validate(
                {
                    "id": key(store.name + "/" + dish),
                    "restaurant_id": store.id,
                    "name": dish,
                    "cuisine": store.cuisine,
                    "diet": DIETS[diet],
                    "tastes": [taste],
                    "grams": grams,
                    "kcal": int(kcal),
                    "protein_g": int(protein),
                    "portion": "low"
                    if grams < 200
                    else "medium"
                    if grams < 340
                    else "high",
                    "price_paise": int(paise),
                    "packaging_paise": 300 if grams < 250 else 500,
                    "eta_minutes": 12 + (index * 3) % 13 + grams // 50,
                    "stock": 20 + grams % 17,
                }
            )
        )
    windows: list[Window] = []
    items: list[Item] = []
    for offset, campus in enumerate(campuses):
        for day in range(7):
            for slot, (meal, start) in enumerate(
                [("breakfast", 450), ("lunch", 735), ("dinner", 1140)]
            ):
                window = Window.model_validate(
                    {
                        "id": key(f"{campus.city}/{day}/{meal}"),
                        "campus_id": campus.id,
                        "weekday": day + 1,
                        "meal": meal,
                        "start_minute": start,
                        "end_minute": start + 120,
                    }
                )
                windows.append(window)
                main = WEEK[(day + offset * 2) % 7][slot]
                for food in [
                    main,
                    SIDES[slot],
                ]:
                    items.append(
                        Item(
                            id=key(f"{window.id}/{food}"),
                            window_id=window.id,
                            name=food,
                            diet="non-vegetarian"
                            if food.startswith(("Egg", "Chicken"))
                            else "vegetarian",
                        )
                    )
    return Catalogue(
        campuses=campuses,
        pricing_rules=[rule],
        restaurants=stores,
        dishes=dishes,
        coupons=coupons,
        mess_windows=windows,
        mess_items=items,
    )
