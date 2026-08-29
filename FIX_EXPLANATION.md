# Fix: Item's Purchase Price now updates from real purchases, and Selling Price must exceed it

## Why the Inventory page showed Rs 40 while you received at a different rate

`Item.purchase_price` (shown on the Inventory item page's "Pricing"
card) was, by design, a **static default** set once — its own field
help text literally says *"Default cost price used when receiving
stock."* It was never touched again after that, no matter what rate you
actually paid on later purchases.

Meanwhile, `Stock.average_cost` ("Average cost" on that same page, Rs 38
in your screenshot) **was** already being correctly updated on every
receipt — that's a genuine weighted-average across every purchase ever
received for that item. So the two numbers you saw (`purchase_price` =
40 vs `average_cost` = 38) were never actually meant to be the same
thing, but neither of them told you "what did I pay *this time*," which
is what you were looking for.

Each purchase you make already has its own real, unique record — the
`PurchaseOrder` (e.g. `PUR-2026-0006`) and its line-item `rate` (the 80
or 100 you typed into the Purchases screen). That data existed and was
correct; it just never flowed back into the Item's own `purchase_price`
field.

## The fix

**`apps/purchases/services.py`**, in `create_goods_receipt()` — the
function that runs every time you click "Receive" against a real
Purchase Order. Right after stock is received at that purchase's rate,
it now also updates `Item.purchase_price` to match:

```python
locked_item = Item.objects.select_for_update().get(pk=purchase_item.item_id)
if locked_item.purchase_price != purchase_item.rate:
    locked_item.purchase_price = purchase_item.rate
    locked_item.save(update_fields=["purchase_price", "updated_at"])
```

So from now on, every time you receive a purchase, the Item's
`purchase_price` becomes whatever you actually paid on **that specific,
unique purchase** — no longer frozen at whatever was typed in once when
the item was first created.

This is scoped specifically to real Purchase Order receipts (tied to a
`purchase_number`) — it does **not** fire on other, unrelated stock
operations like opening-balance entries or manual adjustments, since
those don't represent a real negotiated purchase price.

**`apps/inventory/serializers.py`**, `ItemDetailSerializer.validate()` —
added the rule you asked for directly: **selling price must be greater
than purchase price.** Whenever purchase price and selling price are
both set (and both nonzero — a brand-new item with no price set yet
isn't blocked), saving a selling price that's less than or equal to the
purchase price is now rejected with a clear error:

> "Selling price (Rs 90.00) must be greater than the purchase price
> (Rs 100.00)."

**Important design choice:** receiving stock itself is never blocked by
this rule. If a new purchase comes in at a higher cost than your current
selling price, the receipt still goes through — receiving physical
goods is a logistics event and must always be allowed to succeed. What
happens instead is the Item's Pricing card will now visibly show the
selling price no longer exceeding the purchase price, and the very next
time anyone tries to save an edit to that item's pricing, they'll be
required to fix it before it saves. This avoids the system silently
guessing a new selling price on your behalf, which isn't something it
should decide for you.

## Verified end-to-end

Ran this against a real (SQLite) database, not just a syntax check:

1. Created an item "Plastic" with `purchase_price=40, selling_price=80`
   (matching your screenshot).
2. Created a real Purchase Order + line at `rate=100` and ran the exact
   same `create_goods_receipt()` the Receive button calls.
3. Confirmed `Item.purchase_price` became `100` afterward — no longer
   stuck at 40 — while `selling_price` stayed untouched at `80`, and the
   receipt itself completed successfully.
4. Confirmed trying to save `selling_price=90` (still ≤ the new cost of
   100) is now rejected; saving `selling_price=150` succeeds.
5. Confirmed creating a brand-new item with only a purchase price set
   (no selling price yet) still works fine — the rule only engages once
   both prices are real, nonzero values.

No frontend changes were needed — the Inventory item page already
displays `purchase_price`/`selling_price` from the API, so it will just
start showing the correct, up-to-date number automatically.
