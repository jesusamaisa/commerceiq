# Query optimisation: three measured cases

Measured on PostgreSQL 16 in Docker (default settings), Intel i5-13500H, 32 GB RAM.
Cases 2 and 3 can be repeated with `commerceiq benchmark`, which also checks that both versions
return the same rows.

| Case | Before | After |
|---|---:|---:|
| 1. Removing the overlapping workbook sheet (1.07 M rows) | stopped after 57 s, unfinished | full model builds in 15 s |
| 2. Products bought together (9.1 M joined rows) | 13.4 s | 6.2 s |
| 3. Order history of one customer (99 K rows) | 7.84 ms | 0.64 ms |

## 1. A correlated subquery that cannot become a join

The first version of `stg_retail_lines` filtered rows like this:

```sql
WHERE NOT (r.source_sheet = 1 AND EXISTS (SELECT 1 FROM raw.online_retail AS later
                                          WHERE later.source_sheet = 2 AND later.invoice = r.invoice))
```

`EXISTS` on its own is turned into a semi-join. Inside `NOT (... AND ...)` it is not, and the plan
showed a `SubPlan` with a sequential scan for every row, at an estimated cost of 1.46 billion:

```
Seq Scan on online_retail r  (cost=0.00..1462910233.56 rows=803606)
  Filter: ((source_sheet <> 1) OR (NOT (SubPlan 1)))
  SubPlan 1
    ->  Seq Scan on online_retail later
```

The fix is an anti-join (`LEFT JOIN ... WHERE s2.invoice IS NULL`) against the distinct invoices of
the second sheet. PostgreSQL builds one hash table and scans each side once.

## 2. Aggregating before joining labels

The original query joined product names first and then grouped 9.1 million rows by two long text
columns. The hash table did not fit in `work_mem` and spilled to disk:

```
HashAggregate  Batches: 257  Memory Usage: 8209kB  Disk Usage: 769216kB
```

The new version groups by two integer keys, drops rare pairs with `HAVING`, and only then joins the
names. Raising `work_mem` to 256 MB on top of that saved only another 0.5 s, so the default stays.
The remaining time is the 9.1 million-row self join itself.

## 3. An index for a point lookup

`fact_orders` has an index on `(customer_unique_id, purchased_at)`. Without it, PostgreSQL reads all
99,441 rows to return 17.

**Measurement trap.** The first benchmark reported no difference at all. psycopg prepares a statement
after five executions, and the cached plan kept using the index even after `enable_indexscan` was
switched off. The benchmark now runs with `prepare=False`, and the plans were checked with `EXPLAIN`.
