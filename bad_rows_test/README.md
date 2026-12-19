# TEST DATA: made by our team, not by ABC Motors

Each row breaks one rule, to prove that bad rows are caught. Never mix this with the company files.

| File | Row | What is wrong | Expected result |
|---|---|---|---|
| production | PO90001 | VIN has 16 characters | `INVALID_VIN` |
| production | PO00001 | operation is MERGE | `UNKNOWN_OPERATION` |
| production | PO99999 | UPDATE for an order we never saw | `UNKNOWN_KEY` |
| sales | (blank) | invoice_id is missing | `MISSING_KEY` |
| sales | INV90001 | net is not gross - discount | `NET_MISMATCH` |
| sales | INV90002 | discount is negative | `NEG_AMOUNT` |
| sales | INV90003 | currency is USD | `UNSUPPORTED_CURRENCY` |
| sales | INV90004 | sold before it was built | `SALE_BEFORE_BUILD` |
| sales | INV90005 | gross amount is text | `BAD_VALUE` |
| sales | INV90006 | same row sent twice | loaded once, the copy is `DUPLICATE_ROW` |
| sales | INV90007 | dealer DL99 is not in the master | loaded with dealer key -1 |
| sales | INV00014 | change is older than the one we have | `STALE_CHANGE` |
