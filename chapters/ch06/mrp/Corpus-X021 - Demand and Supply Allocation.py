from datetime import date
from collections import defaultdict

demand = [
    ("ord-001", date(2026, 11, 15), 20),
    ("ord-002", date(2026, 11, 30), 10),
    ("ord-003", date(2026, 12, 22), 4),
]

supply = [
    ("ON_HAND", date.min, 3),
    ("WO-001", date(2026, 11, 10), 15),
    ("WO-002", date(2026, 12, 4), 5),
    ("WO-003", date(2026, 12, 27), 15),
]

def allocate(demand, supply):
    allocations = []
    remaining_supply = [
        {
            "source": source,
            "available_date": available,
            "remaining": qty
        }
        for source, available, qty in
        sorted(supply, key=lambda x: x[1])
    ]

    for order, desired_date, required_qty in sorted(
        demand, key=lambda x: (x[1], x[0])
    ):
        remaining = required_qty

        for source in remaining_supply:
            if remaining == 0:
                break

            if source["remaining"] <= 0:
                continue

            allocated = min(
                remaining,
                source["remaining"]
            )

            allocations.append({
                "order": order,
                "source": source["source"],
                "quantity": allocated,
                "desired_date": desired_date,
                "available_date": source["available_date"],
                "on_time": (
                    source["available_date"] <= desired_date
                )
            })

            source["remaining"] -= allocated
            remaining -= allocated

        if remaining > 0:
            allocations.append({
                "order": order,
                "source": "SHORTAGE",
                "quantity": remaining,
                "desired_date": desired_date,
                "available_date": None,
                "on_time": False
            })

    return allocations, remaining_supply


allocations, remaining_supply = allocate(demand, supply)

for row in allocations:
    print(row)