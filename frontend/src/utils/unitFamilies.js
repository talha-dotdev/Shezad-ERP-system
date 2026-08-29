// Pre-handover fix — Unit-of-Measurement families.
//
// Client-side mirror of apps.inventory.models.Item.UNIT_CONVERSION_FACTORS
// / Item.compatible_units_for_unit. This is deliberately just a display/
// UX helper for unit dropdowns and live previews — the REAL,
// authoritative compatibility check and conversion math always happen
// server-side (apps.inventory.services.validate_unit_for_item /
// convert_to_item_unit, enforced in both PurchaseItemSerializer and
// SalesItemInputSerializer, and again inside confirm_sale). If this
// table and the backend's ever drift apart, the backend wins; worst
// case here is a dropdown or preview briefly offering/showing the wrong
// thing until this file is updated to match — it never changes what
// actually gets written to inventory.
//
// Keep this in sync with Item.UNIT_CONVERSION_FACTORS whenever a unit
// or family is added/changed on the backend.

export const UNIT_LABELS = {
  pcs: "Pieces",
  kg: "Kilogram",
  ton: "Ton",
  gram: "Gram",
  litre: "Litre",
  millilitre: "Millilitre",
  meter: "Meter",
  centimetre: "Centimetre",
  kilometre: "Kilometre",
  box: "Box",
  bag: "Bag",
};

const UNIT_FAMILY = {
  kg: "weight",
  ton: "weight",
  gram: "weight",
  litre: "volume",
  millilitre: "volume",
  meter: "length",
  centimetre: "length",
  kilometre: "length",
  pcs: "count",
  box: "other",
  bag: "other",
};

// Conversion factor relative to each family's fixed reference unit
// (KG for weight, LITRE for volume, METER for length, PCS for count) —
// mirrors Item.UNIT_CONVERSION_FACTORS's second element exactly.
const UNIT_FACTOR = {
  kg: 1,
  ton: 1000,
  gram: 0.001,
  litre: 1,
  millilitre: 0.001,
  meter: 1,
  centimetre: 0.01,
  kilometre: 1000,
  pcs: 1,
  box: 1,
  bag: 1,
};

/** All unit values compatible with an item whose own base unit is
 * `itemUnit` — same measurement family, except the OTHER family
 * (box/bag), which is only ever compatible with itself (no fixed
 * conversion exists between a "box" and anything else). */
export function compatibleUnitsForItemUnit(itemUnit) {
  const family = UNIT_FAMILY[itemUnit];
  if (!family || family === "other") return itemUnit ? [itemUnit] : Object.keys(UNIT_LABELS);
  return Object.keys(UNIT_FAMILY).filter((unit) => UNIT_FAMILY[unit] === family);
}

/** Options list (value+label pairs) for a <select>, filtered to what's
 * compatible with the given item. Falls back to every unit if no item
 * (or no unit on the item) is known yet, so a line with nothing
 * selected isn't stuck with an empty dropdown. */
export function unitOptionsForItem(item) {
  const units = item && item.unit ? compatibleUnitsForItemUnit(item.unit) : Object.keys(UNIT_LABELS);
  return units.map((value) => ({ value, label: UNIT_LABELS[value] || value }));
}

/** Converts `quantity` (given in `fromUnit`) into the equivalent
 * quantity in `itemUnit` — for the live stock-availability preview
 * only (see SalesOrderFormPage's stockAvailabilityFor). Returns null if
 * the two units aren't in the same family, so callers can fall back to
 * "can't preview this line's stock" instead of showing a wrong number. */
export function convertToItemUnit(itemUnit, quantity, fromUnit) {
  if (fromUnit === itemUnit) return quantity;
  const family = UNIT_FAMILY[itemUnit];
  if (!family || UNIT_FAMILY[fromUnit] !== family || family === "other") return null;
  const quantityInReference = quantity * UNIT_FACTOR[fromUnit];
  return quantityInReference / UNIT_FACTOR[itemUnit];
}

// Pre-handover fix — unit-aware pricing (Problem 2). Mirrors
// apps.inventory.services.convert_price_from_item_unit exactly: given a
// price already expressed per ONE `itemUnit` (almost always the item's
// average_cost — the canonical cost basis), returns the equivalent
// price per ONE `toUnit`. This is the reverse direction from
// convertPriceToItemUnit below — a price converts the OPPOSITE way a
// quantity does (a bigger unit means a bigger price for that one unit,
// not a smaller one), so this multiplies by the same factor
// convertToItemUnit divides by.
export function convertPriceFromItemUnit(itemUnit, pricePerItemUnit, toUnit) {
  if (pricePerItemUnit === null || pricePerItemUnit === undefined) return null;
  if (toUnit === itemUnit) return pricePerItemUnit;
  const family = UNIT_FAMILY[itemUnit];
  if (!family || UNIT_FAMILY[toUnit] !== family || family === "other") return null;
  const unitsPerOneToUnit = convertToItemUnit(itemUnit, 1, toUnit);
  if (unitsPerOneToUnit === null) return null;
  return pricePerItemUnit * unitsPerOneToUnit;
}

// The reverse direction — a price already per ONE `fromUnit` (e.g. what
// the person just typed as a Purchase line's rate, Rs/ton), converted
// to the equivalent price per ONE `itemUnit` — used for a live landed-
// cost-style preview while entering a Purchase line, mirroring
// apps.inventory.services.convert_price_to_item_unit.
export function convertPriceToItemUnit(itemUnit, price, fromUnit) {
  if (price === null || price === undefined) return null;
  if (fromUnit === itemUnit) return price;
  const family = UNIT_FAMILY[itemUnit];
  if (!family || UNIT_FAMILY[fromUnit] !== family || family === "other") return null;
  const unitsPerOneFromUnit = convertToItemUnit(itemUnit, 1, fromUnit);
  if (!unitsPerOneFromUnit) return null;
  return price / unitsPerOneFromUnit;
}

// Pre-handover fix — re-express a price already per ONE `fromUnit` as
// the equivalent price per ONE `toUnit`, pivoting through the item's own
// base unit (composes the two functions above). This is what a Sale/
// Purchase line's Rate field needs when its Unit is changed after a
// price was already typed in: Rs 150/meter must become Rs 1.5/centimetre
// — the SAME underlying price, re-expressed — not a stale "150" that
// silently now means something 100x too expensive or too cheap. Returns
// null (leave the rate untouched) if fromUnit/toUnit aren't actually
// compatible with itemUnit's family.
export function convertPriceBetweenUnits(itemUnit, price, fromUnit, toUnit) {
  if (price === null || price === undefined) return null;
  if (fromUnit === toUnit) return price;
  const pricePerItemUnit = convertPriceToItemUnit(itemUnit, price, fromUnit);
  if (pricePerItemUnit === null) return null;
  return convertPriceFromItemUnit(itemUnit, pricePerItemUnit, toUnit);
}
