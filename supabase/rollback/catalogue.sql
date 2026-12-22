-- Disposable databases only. Fails if other objects depend on the catalogue.
drop table wte.mess_items,wte.mess_windows,wte.coupons,wte.dishes,wte.restaurants,wte.pricing_rules,wte.campuses;
drop domain wte.diet,wte.money_paise,wte.label;
drop schema wte;
drop role wte_reader;
