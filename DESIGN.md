# Database Design – Mullai Medicals

## 1. Functional dependencies
The purchase register and business brief support these dependencies:

- `supplier_gstin → supplier_name, supplier_city` (GSTIN identifies a distributor).
- `medicine_code → medicine_name, generic_name, schedule, pack_size, gst_pct`.
- `(medicine_code, batch_no) → expiry, mrp` (batch number is only unique within a medicine).
- `(supplier_gstin, invoice_no) → invoice_date, store_code` (invoice number is unique per supplier).
- `(invoice_no, medicine_code, batch_no) → qty, rate` for a purchase-register line.
- `store_code → city, opened_on`.
- `customer_id → name, phone, city, joined_on`.

## 2. Anomalies in the flat sheet
- **Update anomaly:** a supplier's name/city/phone is repeated on many purchase rows. Correcting a distributor spelling in only some rows leaves conflicting supplier identities. The same issue appears where medicine labels are repeated; PCM500 and AML5 have spelling variants, so a one-row correction would not repair every occurrence.
- **Insert anomaly:** a new supplier or medicine cannot be recorded cleanly until it appears on a purchase invoice, because supplier and medicine details exist only alongside invoice/batch data.
- **Delete anomaly:** deleting the last purchase row for a medicine/batch can also erase the only copy of its medicine description or supplier details from the flat sheet.

## 3. Steps to 3NF
- **1NF:** separate the repeating `supplier_phones` values into one phone per row; keep each purchase line atomic.
- **2NF:** move supplier, medicine, store and invoice facts away from line-level facts. The purchase-line key is `(invoice_id, batch_id)` and its `qty` and `rate` depend on that whole key.
- **3NF:** remove transitive dependencies by placing supplier attributes in `suppliers`, medicine attributes in `medicines`, batch attributes in `batches`, store attributes in `stores`, and customer attributes in `customers`. Purchase-side tables are `suppliers`, `supplier_phones`, `medicines`, `batches`, `purchase_invoices`, and `purchase_lines`; `stock` records the store/batch balance.

## 4. Rules → constraints
| Rule | Table(s) | Enforcement |
|---|---|---|
| B1 | stores | NOT NULL, UNIQUE, three-capital-letter CHECK |
| B2 | suppliers | NOT NULL, UNIQUE GSTIN, length/case CHECK |
| B3 | supplier_phones | composite PK, digit/length CHECK, FK ON DELETE CASCADE |
| B4 | medicines | UNIQUE code, NOT NULL, schedule/pack/GST CHECKs |
| B5 | batches | FK, UNIQUE(medicine_id,batch_no), positive MRP |
| B6 | purchase_invoices | FKs, UNIQUE(supplier_id,invoice_no) |
| B7 | purchase_lines | composite PK, positive qty/rate, invoice FK ON DELETE CASCADE |
| B8 | stock | composite PK, qty CHECK >= 0, restrictive FKs |
| B9 | customers | NOT NULL, UNIQUE phone, ten-digit CHECK |
| B10 | bills | store/customer FKs, optional customer, payment CHECK |
| B11 | bills, bill_items, batches, stores | positive item CHECK, PK/FKs with RESTRICT for referenced entities |
| B12 | h1_register, bills | required prescription/time, positive qty, bill FK ON DELETE RESTRICT |

## 5. Extension – prescriptions and doctors
```sql
CREATE TABLE doctors (
  doctor_id INTEGER PRIMARY KEY,
  registration_no TEXT NOT NULL UNIQUE,
  name TEXT NOT NULL,
  clinic TEXT NOT NULL
);
CREATE TABLE prescriptions (
  prescription_id INTEGER PRIMARY KEY,
  prescription_ref TEXT NOT NULL UNIQUE,
  doctor_id INTEGER NOT NULL REFERENCES doctors(doctor_id) ON DELETE RESTRICT,
  customer_id INTEGER NOT NULL REFERENCES customers(customer_id) ON DELETE RESTRICT,
  prescribed_on TEXT NOT NULL
);
```
`bills.prescription_ref` could become a foreign key to `prescriptions(prescription_ref)` (or be replaced by `prescription_id`). This links a prescription to its doctor and customer while allowing a bill to reference the prescription used for the sale.
