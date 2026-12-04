# Numeric formatting extracted from the Study 3 collector. No collection entry points.
from decimal import Decimal
COST_UNIT = 10**9

def usd(nano):
    return str(Decimal(nano)/COST_UNIT)

