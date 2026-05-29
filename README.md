# SAVEUR Restaurant OS v2

An advanced, full-stack Restaurant Management System (RMS) designed for seamless operations, from table booking to kitchen orchestration and final billing. **SAVEUR** provides a modern, high-performance interface for admins, staff, and customers alike.

---

## 🚀 Tech Stack

- **Backend:** Python 3.x, Flask (Lightweight & Scalable)
- **Database:** SQLite (Zero-config, persistent, and fast with WAL mode)
- **Frontend:** Modern Vanilla JavaScript (SPA architecture), HTML5, CSS3 (Custom design system)
- **Design:** Modern dark-themed UI, responsive layouts, interactive sheets, and real-time status updates.
- **Fonts:** Cormorant Garamond (Display), Outfit (Body), Fira Code (Monospace).

---

## ✨ Key Features

### 🏢 Core Operations
- **Multi-Role System:** Dedicated dashboards for Admins, Customers, Waiters, and Kitchen staff.
- **Table Management:** Real-time table status (Available/Occupied/Payment Requested) with location mapping.
- **Session Tracking:** Unique session IDs to track customer history and batch multiple orders.
- **First-time Setup:** Onboarding for branding, license (FSSAI), and tax (GST) details.

### 🍽️ Menu & Ordering
- **Hierarchical Menu:** 4-tier organization (Division → Section → Department → Menu Item).
- **Combo Items:** Group items with custom quantities and auto-calculated "Savings" hints.
- **Smart Order Flow:** Batched ordering; items move through Pending, Approved, Cooking, Ready, and Served states.
- **Unit Labels:** Specific quantity info (e.g., "1 plate = 4 pcs") visible to everyone.

### 🏷️ Promotion & Offer Engine
- **Versatile Offers:** BOGO, Bill-level %, Flat discounts, and "Buy X Get Y" logic.
- **Automatic Calculation:** Real-time discount application in carts and final bills.
- **BOGO Consistency:** Ensures Kitchen prepares the correct total (billed + free) while billing remains accurate.

### 💳 Advanced Billing & Payments
- **Split Payments:** Multi-mode settlement (Cash + UPI + Card).
- **Admin Overrides:** Apply additional discounts at checkout.
- **Loyalty System:** Identifies "Returning Customers" and applies loyalty perks.
- **Receipt Printing:** Browser-based professional receipt generation.

---

## 👥 User Roles & Workflows

### 👑 Admin
- **Setup & Control:** Manage Users, Tables, Menu, and Offers.
- **Orchestration:** Approve orders, assign waiters, and process final payments.

### 🍽️ Customer
- **Digital Menu:** Browse rich menu items with ratings and emoji.
- **Order Tracking:** Monitor order progress from the table.
- **Checkout:** Request payment and provide detailed feedback on items and service.

### 🤵 Waiter
- **Service Desk:** View assigned tables/orders and mark items as "Served".
- **Tracking:** Monitor personal performance and serving efficiency.

### 👨‍🍳 Kitchen
- **Queue Management:** View approved items with combo breakdowns.
- **Production:** Move items to "Cooking" and "Ready" for waiter pickup.

---

## 🛠️ Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/yourusername/saveur-restaurant-os.git
   cd saveur-restaurant-os
   ```

2. **Install dependencies:**
   ```bash
   pip install flask
   ```

3. **Run the application:**
   ```bash
   python app.py
   ```
   - Access at `http://localhost:5000` or via your LAN IP on other devices.

---

## 📖 End-to-End Lifecycle Example

Experience the full journey of a dining session in SAVEUR:

### Phase 1: Preparation (Admin)
- **Create Table:** Admin adds "Table 5" with a capacity of 4 in the "Rooftop" area.
- **Create Offer:** Admin creates a "Weekend Feast" BOGO: *Buy 1 Naan Get 1 Free*.
- **Add Menu Item:** Admin adds "Butter Naan" (Rs. 60) and tags the BOGO offer to it.

### Phase 2: Session Kickoff (Reception/Admin)
- **Check-in:** A customer, "John Doe", arrives. Admin clicks **+ New Session** for Table 5.
- **Identify:** John provides his mobile. The system flags him as a **"Returning Customer"** and applies a 5% loyalty discount automatically.
- **Active:** John receives his **Session ID** (e.g., `sess_12345`).

### Phase 3: The Order (Customer)
- **Login:** John scans a QR code (or enters the ID) and enters his mobile to join the session.
- **Browse:** John sees "Butter Naan" with a "BOGO" tag. He adds 2 to his cart.
- **Offer Logic:** The cart shows: *Order 2 → +2 Free = 4 Total*.
- **Submit:** John submits the order. It appears as **Pending** in the Admin dashboard.

### Phase 4: Production (Admin & Kitchen)
- **Approval:** Admin sees John's order, checks the items, and clicks **Approve All**.
- **Assignment:** Admin clicks **+ Assign Waiter** and picks "Ramesh".
- **Kitchen View:** The Kitchen Team sees: *4 Butter Naan (2+2 Free)*. They click **Start Cooking**.
- **Ready:** Once prepared, the Kitchen clicks **Ready**. Waiter Ramesh gets a notification.

### Phase 5: Service (Waiter)
- **Serve:** Ramesh picks up the 4 Naans and brings them to Table 5. He clicks **Serve** on his dashboard.
- **Tracking:** The item status updates to **Served** on John's mobile in real-time.

### Phase 6: Settlement (Customer & Admin)
- **Payment Request:** John finished his meal. He clicks **Request Payment** on his phone.
- **Admin Review:** Admin opens the session, sees the 5% loyalty discount + the BOGO applied. 
- **Approval:** Admin clicks **Approve Bill**. John can now see the final net amount on his phone.
- **Closure:** John pays via UPI. Admin selects **UPI** as the payment mode and clicks **Confirm & Close Session**.
- **Finality:** The table becomes "Available" again. A professional receipt is generated and printed.
- **Feedback:** John leaves a 5-star rating for the "Butter Naan" and Ramesh's service.

---

## 🛡️ License
Distributed under the MIT License. See `LICENSE` for more information.

---
*Built with ❤️ for the Modern Restaurateur.*
