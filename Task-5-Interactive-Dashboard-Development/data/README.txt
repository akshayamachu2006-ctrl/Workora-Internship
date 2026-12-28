ZEPHYRLINK FIBRE DASHBOARD DATA
================================
LIVE DASHBOARD
==============

Streamlit App: https://zephyrlink-fibre-dashboard.streamlit.app
Made-up practice data for Workora Data Analytics, Task 5. Zephyrlink Fibre is
not a real company. City names and positions are real; everything else is made up.

FILES AND COLUMNS

monthly_bills.csv   one row per bill: one customer, one month
  InvoiceID       key of the bill
  CustomerID      joins to customers.csv
  BillMonth       month billed, as YYYY-MM (Dec 2025 to Nov 2026)
  PlanID          plan billed that month; joins to plans.csv
  AmountINR       amount billed in rupees (plan price, sometimes plus a small add-on)
  PaidOnTime      Yes or No

customers.csv       one row per customer
  CustomerID      key of the customer
  SignupDate      date the customer joined (YYYY-MM-DD)
  City            joins to cities.csv
  PlanID          current plan (join plans to the bills, not here)
  ContractType    Month-to-month, One year or Two year
  PaymentMethod   UPI AutoPay, Credit card, Net banking or Cash at store
  AgeBand         age group of the account holder
  Churned         Yes if the customer has left
  ChurnDate       date the customer left (blank if still a customer)

plans.csv           one row per plan
  PlanID, PlanName, SpeedMbps, ListPriceINR, PlanCategory (Basic, Standard,
  Premium or Ultra)

cities.csv          one row per city where Zephyrlink sells
  City, State, Region (North, South, East, West, Central or Northeast),
  Latitude, Longitude, LaunchMonth (YYYY-MM)

HOW THEY JOIN
  monthly_bills.CustomerID -> customers.CustomerID   (many to one)
  monthly_bills.PlanID     -> plans.PlanID           (many to one)
  customers.City           -> cities.City            (many to one)

NOTES ON THE DATA
  - A customer gets a bill for every month they are a customer, including the
    month they leave.
  - Customers who left before December 2025 have no bills in this file.
  - Check figures for the KPI cards are in 2-dashboard-brief.pdf.
