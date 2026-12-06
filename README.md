# EventHall — Hall Booking & Event Services Platform Prototype

A demo-ready, multi-role Django prototype connecting banquet venues, verified event artisans (decorators, caterers, photographers, DJs), and celebration planners with transparent tariffs, 18% GST calculation, unified event carts, and tax invoicing.

---

## 🚀 Quick Start (Local Setup)

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run database migrations**:
   ```bash
   python manage.py migrate
   ```

3. **Populate realistic Indian demo data**:
   ```bash
   python manage.py seed_demo_data
   ```

4. **Launch the development server**:
   ```bash
   python manage.py runserver
   ```
   Open your browser at: `http://127.0.0.1:8000/`

---

## 👥 Demo Accounts (Credentials)

| Role | Email / Username | Password | Direct Dashboard / Features |
|---|---|---|---|
| **Platform Admin** | `admin@hallbooking.com` | `AdminPass123!` | MRR Analytics, Tenant Suspension/Reactivation, SaaS Plans |
| **Tenant Owner** | `owner@grandpalace.com` | `OwnerPass123!` | Grand Palace Hospitality: Halls Catalog, Locations, Bookings |
| **Tenant Manager** | `manager@grandpalace.com` | `ManagerPass123!` | Delegated Venue Manager: Booking Approvals & Rejections |
| **Customer** | `customer@example.com` | `CustomerPass123!` | Venue Bookings, Vendor Quotations, Cart & Invoice #INV-2026-0042 |
| **Vendor** | `vendor@royaldecor.com` | `VendorPass123!` | Royal Décor: Service Packages, Quotations & Enquiry Response |

> 💡 **Tip:** The sign-in page (`/accounts/login/`) includes **One-Click Autofill Buttons** for each role.

---

## 🌟 Key Demonstration Workflows

1. **Public Discovery & Venue Comparison (No Login Required)**
   - Browse venues at `/halls/` with filters: City, Guest Capacity, Budget Range, Hall Type (Indoor/Outdoor/Combined), and Amenities.
   - Dynamic **Recommendation Match Score (0–100%)** with factor explanation.
   - Select two venues using the comparison checkboxes or visit `/halls/compare/?h1=6&h2=7` for a side-by-side decision matrix.
   - Attempting to book while unauthenticated cleanly redirects to login with `?next=` and returns afterwards.

2. **Vendor Discovery & Quotation Workflow**
   - On each hall detail page (`/halls/<id>/`), browse verified vendors operating in the same city.
   - Submit custom requirements directly via the **"Send Enquiry"** modal.
   - Log in as the vendor (`vendor@royaldecor.com`) at `/vendors/enquiries/` to inspect requirements and provide a price quote.
   - Return as customer at `/vendors/my-enquiries/` to **Accept** or **Decline** the quotation.
   - *Business Rule Enforcement:* Unresolved enquiries cannot be booked or added to cart.

3. **Unified Event Cart & Official Tax Invoicing**
   - Combine an approved venue reservation with accepted vendor services at `/bookings/cart/`.
   - Itemised breakdown with **18% GST** on hall services and refundable security deposits.
   - Complete the simulated demo payment at `/bookings/checkout/`.
   - Generates an official printable tax invoice at `/bookings/invoice/<id>/` with a functional **Print / Save as PDF** option.

4. **Multi-Branch Tenant Management**
   - Manage multiple property branches at `/dashboard/tenant/locations/`.
   - Create, edit, and toggle live/draft status for banquet halls at `/dashboard/tenant/halls/`.
   - Approve or reject booking requests with custom rejection notes at `/bookings/manage/`.

5. **Platform Governance & Subscription Plans**
   - Superuser console at `/dashboard/admin/` with Platform MRR calculation and Active vs Suspended tenant counters.
   - Suspend non-compliant organisations with custom compliance notes (e.g. *Bangalore Heritage Venues* is pre-seeded as suspended).
   - Reactivate suspended organisations in real-time.
   - Interactive preview of **Starter** (₹4,999/mo), **Professional** (₹12,999/mo), and **Enterprise** (₹29,999/mo) plans.

6. **UI / UX Features**
   - **Light & Dark Theme Toggle**: Visible theme switch in the top navbar (`#theme-toggle`) persisted in `localStorage`.
   - Responsive layouts, modern typography, and status badges.

