# B-D Tool: Centralized Beneficiary Documentation Tool

B-D Tool is a full-stack web application designed to automate and streamline the citizen data management lifecycle for public welfare programs. It replaces slow, manual verification workflows with a highly efficient, asset-light, centralized digital portal.

---

## 🚀 Features

### 🔒 Secure Role-Based Authentication
* Separate, secure login portals for Administrative users and standard Applicants.
* Secure password management utilizing cryptographic hashing (`werkzeug.security`) to prevent plain-text exposure.

### 📋 Dynamic Registry Ledger
* A central, real-time administrative dashboard to track all registered beneficiaries.
* Advanced data control allowing admins to instantly **search, filter, and track** applicants by name or identity details.

### 🔄 Real-Time Application Lifecycle
* Live state management allows administrators to review physical uploads and update application status smoothly between **Pending**, **Approved**, or **Rejected**.
* Confirmation framework protocols to safely purge or delete records while keeping database dependencies intact.

### 📄 Automated PDF Document Generation
* Built-in document auditing allowing admins to natively cross-verify uploaded identity proofs.
* System-level logic that auto-generates downloadable PDF transaction receipts on the fly using the **FPDF** engine.

---

## 🛠️ Tech Stack

* **Frontend:** HTML5, CSS3, JavaScript, Jinja2 Templates (Modern Glassmorphic UI)
* **Backend Framework:** Flask (Python)
* **Database Management:** MySQL (Relational schema featuring data integrity and `ON DELETE CASCADE` constraints)
* **Libraries Used:** `mysql-connector-python`, `fpdf`, `Werkzeug`

---

## ⚙️ Installation & Setup

### 1. Prerequisites
Ensure you have the following installed on your local environment:
* Python 3.x
* MySQL Server (via XAMPP, WAMP, or MySQL Installer)

### 2. Clone the Repository
```bash
git clone [https://github.com/AfsarAli1204/beneficiary-documentation-tool.git](https://github.com/AfsarAli1204/beneficiary-documentation-tool.git)
cd beneficiary-documentation-tool
