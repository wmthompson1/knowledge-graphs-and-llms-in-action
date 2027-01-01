
William, I would approach this as a time-phased demand-to-supply allocation engine for Manufacturing Resource Planning (MRP II), using SQL to identify eligible demand and supply and Python to perform the allocation.

The important distinction is that your orders are unlinked. Therefore, we need to create proposed fulfillment relationships without modifying the original ERP order relationships.

1. Understand the planning problem

Your example contains:

Planning parameters

Planning date: December 29, 2026
Manufacturing lead time: 5 days
Initial on-hand inventory: 3 units
Allocation priority: Earliest desired demand date first
Supply eligibility: Released work orders
Partial fulfillment: Allowed
Demand
Order	Desired date	Quantity
ord-001	11/15/2026	20
ord-002	11/30/2026	10
ord-003	12/22/2026	4
Total		34

---
Supply
Work order	Status	Due date	Quantity
WO-001	Released	11/10/2026	15
WO-002	Released	12/04/2026	5
WO-003	Released	12/27/2026	15
Total			35

Total theoretical availability:

35 + 3 = 38 units

Total demand: 34 units

The aggregate surplus is 4 units.

However, aggregate availability does not establish whether each order can be fulfilled on time. MRP must consider the timing of supply receipts against demand requirements.

2. Proposed allocation results

Assuming all three work orders are eligible, the 3 on-hand units were available before the first demand date, and receipts become available on their stated due dates:

Demand order	Source	Allocated qty	Availability	Timing
ord-001	On hand	3	Initially	On time
ord-001	WO-001	15	11/10	On time
ord-001	WO-002	2	12/04	Late
ord-002	WO-002	3	12/04	Late
ord-002	WO-003	7	12/27	Late
ord-003	WO-003	4	12/27	Late

Results:

All 34 units can be allocated.
Only 18 units can meet their original requested dates.
16 units are allocated to late supply.
WO-003 has 4 units remaining.

This is a historical reconstruction, not proof of actual fulfillment as of December 29. Actual inventory balances, work-order receipts, shipments, and reservations must be reconciled first.

3. SQL: Prepare the allocation inputs

I recommend keeping the ERP source schema authoritative and producing normalized read-only views.

The following SQL Server example assumes staging views already exist.

-- Demand eligible for planning
SELECT
    order_id,
    item_id,
    desired_date,
    open_qty
FROM staging.demand_orders
WHERE open_qty > 0
  AND linked_work_order_id IS NULL;

-- Eligible released supply
SELECT
    work_order_id,
    item_id,
    due_date,
    remaining_qty
FROM staging.work_orders
WHERE status = 'Released'
  AND remaining_qty > 0;

Do not assume Released means physically received.

The allocation engine must distinguish:

Planned supply
Physically received inventory
Already allocated inventory
Available unreserved inventory

This prevents double-counting.

4. Python: Allocate demand against supply

The simplest reliable starting point is a deterministic, chronological allocation algorithm.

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

This version allocates demand in earliest-due-date order and consumes supply chronologically. It produces the allocation table above.

For production use, I would add an on-time-first allocation pass, followed by a late-supply recovery pass. That prevents earlier demand from consuming supply needed to fulfill another order on time when such reassignment would improve service.

5. Incorporating the 5-day lead time

Lead time serves a different purpose from supply allocation.

For every demand order, calculate:

Required Release Date=Desired Date−5 days\text{Required Release Date}=\text{Desired Date}-5\text{ days}

Assuming calendar days:

Order	Desired date	Required release	Status on 12/29
ord-001	11/15	11/10	Past due
ord-002	11/30	11/25	Past due
ord-003	12/22	12/17	Past due

In SQL Server:

SELECT
    order_id,
    desired_date,
    DATEADD(
        DAY,
        -5,
        desired_date
    ) AS required_release_date
FROM staging.demand_orders;

In a complete MRP engine, lead-time offsetting converts net requirements into planned order release dates.

If your five-day lead time means working days, rather than calendar days, use a manufacturing calendar containing holidays and nonworking days.

6. Recommended production architecture

For your SQLMesh and Python environment, I would separate the solution into four components.

Component	Responsibility
SQL staging	Extract open demand, eligible supply, and available inventory
SQLMesh models	Validate and normalize planning inputs
Python allocation engine	Calculate proposed demand-to-supply relationships
SQL results	Persist allocation details, shortages, and exception messages

I would use a separate allocation result table:

CREATE TABLE planning.mrp_allocation (
    run_id UNIQUEIDENTIFIER NOT NULL,
    demand_order_id VARCHAR(50) NOT NULL,
    supply_reference VARCHAR(50) NOT NULL,
    allocated_qty DECIMAL(18,4) NOT NULL,
    desired_date DATE NOT NULL,
    available_date DATE NULL,
    is_on_time BIT NOT NULL
);

This is a proposed planning schema, not a change to your authoritative ERP schema.

Important safeguards
Never modify original ERP demand-to-supply links.
Never allocate more than the remaining eligible supply.
Never allocate more than the open demand.
Preserve existing reservations.
Track every allocation by planning run.
Reconcile allocations against source quantities.
Keep historical fulfillment and future supply projections separate.
7. One important design decision

Your example raises an interesting optimization question.

Should the algorithm prioritize the oldest customer order, or maximize the number of units delivered on time?

These are not necessarily equivalent.

I recommend supporting three allocation policies:

Policy	Objective
FIFO	Fulfill oldest demand first
Earliest Due Date	Prioritize the earliest required delivery
On-Time Optimization	Maximize quantity fulfilled by promised dates

For your initial example, FIFO and earliest-due-date allocation produce the same order priority.

For a larger production environment, the on-time optimization policy may produce different allocation decisions.

My recommendation

Start with a deterministic, auditable allocation engine, using SQL for preparation and Python for matching.

Then introduce a second optimization layer that evaluates:

Supply availability dates
Customer demand dates
Manufacturing lead time
Partial fulfillment
Shortages
Late fulfillment
Excess supply

The result is a reusable planning engine that can explain not just which work order fulfills which demand, but why that allocation was selected.

The key question to settle next: Should the algorithm allow a work order due after a customer's desired date to fulfill that order as a late allocation, or should it report that demand as a shortage requiring rescheduling?

That decision determines how we implement the next version of the SQL/Python matching logic.
