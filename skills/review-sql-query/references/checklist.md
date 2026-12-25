# SQL review checklist

- Joins have the right keys, and no join multiplies rows by accident.
- Filters on dates use the right time zone.
- `NULL` handling is explicit in comparisons and aggregates.
- Large tables are filtered on an indexed or partitioned column.
- Column names in the output are clear to the person who reads them.
