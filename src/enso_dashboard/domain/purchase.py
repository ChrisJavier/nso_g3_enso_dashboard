from decimal import Decimal, ROUND_HALF_UP, localcontext


KG_PER_QUINTAL = Decimal("45.359237")


def quantity_in_kg(quantity: float, *, quintals: bool) -> Decimal:
    amount = Decimal(str(quantity))
    return amount * KG_PER_QUINTAL if quintals else amount


def purchase_total_usd(price_per_kg: float, kilograms: Decimal) -> str:
    with localcontext() as context:
        context.rounding = ROUND_HALF_UP
        total = Decimal(str(price_per_kg)) * kilograms
        return f"{total:,.2f}"
