-- Replace both values with a reviewed, bounded demand to inspect.
DECLARE @demandType nvarchar(2) = N'CO';
DECLARE @demandBase nvarchar(30) = N'CHANGE_ME';

SELECT
    ID AS id,
    DEMAND_SITE_ID AS demandSite,
    DEMAND_TYPE AS demandType,
    DEMAND_BASE_ID AS demandBase,
    DEMAND_LOT_ID AS demandLot,
    DEMAND_SPLIT_ID AS demandSplit,
    DEMAND_SUB_ID AS demandSub,
    DEMAND_SEQ_NO AS demandSeq,
    DEMAND_NO AS demandNo,
    SUPPLY_SITE_ID AS supplySite,
    SUPPLY_TYPE AS supplyType,
    SUPPLY_BASE_ID AS supplyBase,
    SUPPLY_LOT_ID AS supplyLot,
    SUPPLY_SPLIT_ID AS supplySplit,
    SUPPLY_SUB_ID AS supplySub,
    SUPPLY_SEQ_NO AS supplySeq,
    SUPPLY_NO AS supplyNo,
    ALLOCATED_QTY AS allocated,
    RECEIVED_QTY AS received,
    ISSUED_QTY AS issued,
    SUPPLY_MODE AS supplyMode
FROM dbo.DEMAND_SUPPLY_LINK
WHERE DEMAND_TYPE = @demandType AND DEMAND_BASE_ID = @demandBase
ORDER BY ID
FOR JSON PATH, INCLUDE_NULL_VALUES;
