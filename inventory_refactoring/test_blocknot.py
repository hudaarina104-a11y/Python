import pytest
import subprocess
import sys
from pathlib import Path
from datetime import date

BASE = Path(__file__).resolve().parent
CSV_FILE = BASE / "barakhlo.csv"
GOLDEN_FILE = BASE / "golden_master.txt"


# Перевірка старого коду
def test_old_report():
    result = subprocess.check_output(
        [sys.executable, str(BASE / "blocknot_old.py")],
        cwd=BASE,
        text=True
    )

    assert result == GOLDEN_FILE.read_text(encoding="utf-8")


# Перевірка нового звіту
def test_new_report(capsys):
    from blocknot import zvit

    zvit(CSV_FILE)

    assert capsys.readouterr().out == GOLDEN_FILE.read_text(
        encoding="utf-8"
    )


# Перевірка повторного запуску
def test_double_report(capsys):
    from blocknot import zvit

    zvit(CSV_FILE)
    first = capsys.readouterr().out

    zvit(CSV_FILE)
    second = capsys.readouterr().out

    assert first == second
    assert first == GOLDEN_FILE.read_text(encoding="utf-8")


# Перевірка вартості залежно від стану
@pytest.mark.parametrize(
    "condition, expected",
    [
        ("новий", 300.0),
        ("уживаний", 210.0),
        ("зламаний", 60.0)
    ]
)
def test_total_value(condition, expected):
    from blocknot import Item, Condition

    item = Item(
        "Молоток", "інструменти", 3, 100.0,
        Condition(condition), "гараж"
    )

    assert item.total_value() == pytest.approx(expected)


# Перевірка додавання та дублікатів
def test_add_item():
    from blocknot import Item, Inventory, Condition

    inventory = Inventory()

    item = Item(
        "Молоток", "інструменти", 2, 100.0,
        Condition.NEW, "гараж"
    )

    inventory.add_item(item)

    assert len(inventory.items) == 1

    with pytest.raises(ValueError):
        inventory.add_item(item)


# Перевірка видалення
def test_remove_item():
    from blocknot import load

    inventory = load(CSV_FILE)
    inventory.remove_item("Викрутка")

    assert len(inventory.items) == 6


# Перевірка пошуку за категорією
def test_find_by_category():
    from blocknot import load

    inventory = load(CSV_FILE)
    result = inventory.find_by_category("інструменти")

    assert len(result) == 3


# Перевірка загальної вартості
def test_inventory_value():
    from blocknot import load

    inventory = load(CSV_FILE)

    assert inventory.total_inventory_value() == pytest.approx(1563.7)


# Перевірка текстового представлення
def test_item_str():
    from blocknot import load

    inventory = load(CSV_FILE)

    assert str(inventory.items[0]) == (
        "[інструменти] Гаечний ключ (3 шт.) - "
        "15.0 грн/шт, стан: уживаний"
    )


# Перевірка сортування
def test_sorting():
    from blocknot import load

    inventory = load(CSV_FILE)
    result = inventory.sort_items()

    keys = [(item.category, item.value) for item in result]

    assert keys == sorted(keys)


# Перевірка фільтрації
def test_filter():
    from blocknot import load, Condition

    inventory = load(CSV_FILE)

    result = inventory.filter_items(
        category="інструменти",
        condition=Condition.NEW
    )

    assert len(result) == 2


# Перевірка збереження та завантаження CSV
def test_csv(tmp_path):
    from blocknot import load, Inventory

    inventory = load(CSV_FILE)

    file = tmp_path / "saved.csv"
    inventory.save_to_csv(file)

    restored = Inventory.load_from_csv(file)

    assert [vars(i) for i in inventory.items] == [
        vars(i) for i in restored.items
    ]


# Перевірка, що дата не впливає на порівняння
def test_date():
    from blocknot import Item, Condition

    first = Item(
        "Ключ", "інструменти", 1, 15.0,
        Condition.NEW, "гараж", date(2025, 1, 1)
    )

    second = Item(
        "Ключ", "інструменти", 1, 15.0,
        Condition.NEW, "гараж", date(2026, 1, 1)
    )

    assert first == second


# Перевірка підсумку за категоріями
def test_export_summary():
    from blocknot import load

    inventory = load(CSV_FILE)

    assert inventory.export_summary() == {
        "інструменти": 11,
        "електроніка": 5,
        "металобрухт": 13
    }