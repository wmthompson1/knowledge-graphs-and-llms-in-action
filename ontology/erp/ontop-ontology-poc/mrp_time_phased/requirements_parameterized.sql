-- Bind the five positional parameters in workorder_type, workorder_base,
-- workorder_lot, workorder_split, workorder_sub order before execution.
SELECT WORKORDER_TYPE AS type, WORKORDER_BASE_ID AS base, WORKORDER_LOT_ID AS lot,
       WORKORDER_SPLIT_ID AS split, WORKORDER_SUB_ID AS sub,
       OPERATION_SEQ_NO AS operation, PIECE_NO AS piece, SITE_ID AS site,
       PART_ID AS part, SUBORD_WO_SUB_ID AS subordinate, QTY_PER AS qtyPer,
       QTY_PER_TYPE AS qtyPerType, FIXED_QTY AS fixedQty, CALC_QTY AS calculated,
       ISSUED_QTY AS issued, ALLOCATED_QTY AS allocated, FULFILLED_QTY AS fulfilled,
       USAGE_UM AS unit, REQUIRED_DATE AS requiredDate, STATUS AS status
FROM dbo.REQUIREMENT
WHERE WORKORDER_TYPE = ? AND WORKORDER_BASE_ID = ?
  AND WORKORDER_LOT_ID = ? AND WORKORDER_SPLIT_ID = ?
  AND WORKORDER_SUB_ID = ?
ORDER BY OPERATION_SEQ_NO, PIECE_NO
FOR JSON PATH, INCLUDE_NULL_VALUES;
