import csv
from dataclasses import dataclass, field
from enum import Enum
from datetime import date


# Можливі стани предметів
class Condition(Enum):
    NEW = "новий"
    USED = "уживаний"
    BROKEN = "зламаний"


# Іменовані коефіцієнти вартості
NEW_FACTOR = 1.0
USED_FACTOR = 0.7
BROKEN_FACTOR = 0.2

CONDITION_FACTORS = {
    Condition.NEW: NEW_FACTOR,
    Condition.USED: USED_FACTOR,
    Condition.BROKEN: BROKEN_FACTOR
}


# Клас одного предмета
@dataclass(order=True)
class Item:
    sort_index: tuple = field(init=False, repr=False)

    name: str = field(compare=False)
    category: str = field(compare=False)
    quantity: int = field(compare=False)
    value: float = field(compare=False)
    condition: Condition = field(compare=False)
    location: str = field(compare=False)

    added_at: date = field(
        default_factory=date.today,
        compare=False
    )

    # Визначає порядок сортування
    def __post_init__(self):
        self.sort_index = (self.category, self.value)

    # Обчислює вартість з урахуванням стану
    def total_value(self):
        return (
            self.quantity
            * self.value
            * CONDITION_FACTORS[self.condition]
        )

    # Текстове представлення предмета
    def __str__(self):
        return (
            f"[{self.category}] {self.name} "
            f"({self.quantity} шт.) - "
            f"{self.value} грн/шт, "
            f"стан: {self.condition.value}"
        )


# Клас для управління всіма предметами
@dataclass
class Inventory:
    items: list[Item] = field(default_factory=list)

    # Додавання без дублікатів назв
    def add_item(self, item):
        if any(i.name == item.name for i in self.items):
            raise ValueError("Предмет з такою назвою вже існує")

        self.items.append(item)

    # Видалення предмета за назвою
    def remove_item(self, name):
        for item in self.items:
            if item.name == name:
                self.items.remove(item)
                return True

        return False

    # Пошук предметів за категорією
    def find_by_category(self, category):
        return self.filter_items(category=category)

    # Загальна вартість усіх предметів
    def total_inventory_value(self):
        return sum(item.total_value() for item in self.items)

    # Універсальна фільтрація за будь-якими полями
    def filter_items(self, **kwargs):
        return [
            item for item in self.items
            if all(
                getattr(item, key) == value
                for key, value in kwargs.items()
            )
        ]

    # Сортування за категорією та ціною
    def sort_items(self, reverse=False):
        return sorted(self.items, reverse=reverse)

    # Збереження предметів у CSV
    def save_to_csv(self, filename):
        with open(
            filename, "w",
            encoding="utf-8", newline=""
        ) as file:

            writer = csv.writer(file, delimiter=";")

            for item in self.items:
                writer.writerow([
                    item.name,
                    item.category,
                    item.quantity,
                    item.value,
                    item.condition.value,
                    item.location,
                    item.added_at.isoformat()
                ])

    # Завантаження предметів із CSV
    @classmethod
    def load_from_csv(cls, filename):
        inventory = cls()

        with open(
            filename, encoding="utf-8", newline=""
        ) as file:

            reader = csv.reader(file, delimiter=";")

            for row in reader:
                if not row:
                    continue

                added_at = (
                    date.fromisoformat(row[6])
                    if len(row) > 6
                    else date.today()
                )

                item = Item(
                    name=row[0],
                    category=row[1],
                    quantity=int(row[2]),
                    value=float(row[3]),
                    condition=Condition(row[4]),
                    location=row[5],
                    added_at=added_at
                )

                inventory.add_item(item)

        return inventory

    # Підсумок кількості предметів за категоріями
    def export_summary(self):
        summary = {}

        for item in self.items:
            summary[item.category] = (
                summary.get(item.category, 0)
                + item.quantity
            )

        return summary


# Завантажує новий Inventory при кожному виклику
def load(filename):
    return Inventory.load_from_csv(filename)


# Формує звіт у старому форматі
def zvit(filename):
    inventory = load(filename)

    print("Барахла:", len(inventory.items))

    for item in sorted(
        inventory.items,
        key=lambda i: i.location
    ):
        print(
            item.location, "|",
            item.name, "|",
            item.quantity, "шт |",
            round(item.total_value(), 2)
        )

    print(
        "Разом:",
        round(inventory.total_inventory_value(), 2)
    )


# Запуск програми
if __name__ == "__main__":
    zvit("barakhlo.csv")