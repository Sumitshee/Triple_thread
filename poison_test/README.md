# TEST DATA: made by our team, not by ABC Motors

The sales file has no `vin` column, so the batch can never load. It proves that a broken file is tried
twice, then goes to the dead-letter queue and fires the alarm, and that silver and gold stay untouched.
