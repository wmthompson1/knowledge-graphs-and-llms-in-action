-- Candidate status codes F/R require source-system review.
SELECT
    dsl.ID AS linkId,
    co.ID AS orderNumber,
    co.CUSTOMER_ID AS customerCode,
    col.LINE_NO AS lineNumber,
    col.PART_ID AS partNumber,
    CAST(col.PROMISE_DATE AS date) AS promisedDate,
    wo.TYPE AS workOrderType,
    wo.BASE_ID AS workOrderBase,
    wo.LOT_ID AS workOrderLot,
    wo.SPLIT_ID AS workOrderSplit,
    wo.SUB_ID AS workOrderSub,
    wo.STATUS AS workOrderStatus,
    CAST(wo.SCHED_FINISH_DATE AS date) AS scheduledFinishDate
FROM dbo.DEMAND_SUPPLY_LINK AS dsl
JOIN dbo.CUST_ORDER_LINE AS col
    ON dsl.DEMAND_TYPE = 'CO'
    AND dsl.DEMAND_BASE_ID = col.CUST_ORDER_ID
    AND dsl.DEMAND_SEQ_NO = col.LINE_NO
JOIN dbo.CUSTOMER_ORDER AS co ON co.ID = col.CUST_ORDER_ID
JOIN dbo.WORK_ORDER AS wo
    ON dsl.SUPPLY_TYPE = 'WO' AND wo.TYPE = 'W'
    AND dsl.SUPPLY_BASE_ID = wo.BASE_ID
    AND dsl.SUPPLY_LOT_ID = wo.LOT_ID
    AND dsl.SUPPLY_SPLIT_ID = wo.SPLIT_ID
    AND dsl.SUPPLY_SUB_ID = wo.SUB_ID
WHERE wo.STATUS IN ('F', 'R')
    AND CAST(wo.SCHED_FINISH_DATE AS date) > CAST(col.PROMISE_DATE AS date)
ORDER BY promisedDate, orderNumber, lineNumber, linkId
FOR JSON PATH, INCLUDE_NULL_VALUES;
