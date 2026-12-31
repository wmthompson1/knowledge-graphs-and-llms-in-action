-- Bind part_id (NVARCHAR(30)), then start_date (DATE). End is start + 60 days.
WITH parameters AS (
    SELECT CAST(? AS NVARCHAR(30)) AS part_id, CAST(? AS DATE) AS start_date
),
horizon AS (
    SELECT part_id, start_date, DATEADD(day, 60, start_date) AS end_date
    FROM parameters
)
SELECT
    r.SITE_ID AS site,
    r.PART_ID AS componentPart,
    r.WORKORDER_TYPE AS type,
    r.WORKORDER_BASE_ID AS base,
    r.WORKORDER_LOT_ID AS lot,
    r.WORKORDER_SPLIT_ID AS split,
    r.WORKORDER_SUB_ID AS sub,
    r.OPERATION_SEQ_NO AS operation,
    r.PIECE_NO AS piece,
    r.REQUIRED_DATE AS requiredDate,
    CASE
        WHEN r.REQUIRED_DATE IS NULL THEN 'undated'
        WHEN r.REQUIRED_DATE < h.start_date THEN 'before_horizon'
        WHEN r.REQUIRED_DATE >= h.end_date THEN 'after_horizon'
        ELSE 'within_horizon'
    END AS dateClassification,
    CASE
        WHEN r.REQUIRED_DATE >= h.start_date AND r.REQUIRED_DATE < h.end_date
        THEN DATEADD(day,
            DATEDIFF(day, h.start_date, CAST(r.REQUIRED_DATE AS DATE))
            - DATEDIFF(day, h.start_date, CAST(r.REQUIRED_DATE AS DATE)) % 7,
            h.start_date)
    END AS bucketStart,
    r.QTY_PER AS qtyPer,
    r.QTY_PER_TYPE AS qtyPerType,
    r.FIXED_QTY AS fixedQty,
    r.CALC_QTY AS calculated,
    r.ISSUED_QTY AS issued,
    r.ALLOCATED_QTY AS allocated,
    r.FULFILLED_QTY AS fulfilled,
    r.USAGE_UM AS unit,
    op.SEQUENCE_NO AS matchedOperation,
    wo.PART_ID AS workOrderPart
FROM dbo.REQUIREMENT AS r
CROSS JOIN horizon AS h
LEFT JOIN dbo.OPERATION AS op
    ON r.WORKORDER_TYPE = op.WORKORDER_TYPE
   AND r.WORKORDER_BASE_ID = op.WORKORDER_BASE_ID
   AND r.WORKORDER_LOT_ID = op.WORKORDER_LOT_ID
   AND r.WORKORDER_SPLIT_ID = op.WORKORDER_SPLIT_ID
   AND r.WORKORDER_SUB_ID = op.WORKORDER_SUB_ID
   AND r.OPERATION_SEQ_NO = op.SEQUENCE_NO
LEFT JOIN dbo.WORK_ORDER AS wo
    ON r.WORKORDER_TYPE = wo.[TYPE]
   AND r.WORKORDER_BASE_ID = wo.BASE_ID
   AND r.WORKORDER_LOT_ID = wo.LOT_ID
   AND r.WORKORDER_SPLIT_ID = wo.SPLIT_ID
   AND r.WORKORDER_SUB_ID = wo.SUB_ID
WHERE r.PART_ID = h.part_id
ORDER BY r.REQUIRED_DATE, r.WORKORDER_TYPE, r.WORKORDER_BASE_ID,
         r.WORKORDER_LOT_ID, r.WORKORDER_SPLIT_ID, r.WORKORDER_SUB_ID,
         r.OPERATION_SEQ_NO, r.PIECE_NO;
