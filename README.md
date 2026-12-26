# Sales & Business Management System

A professional web-based **Sales & Business Management System** developed using Python Flask and MySQL to manage business operations, sales transactions, purchases, inventory, customers, suppliers, payments, and expenses through a centralized dashboard.

## Project Overview

The Sales & Business Management System is designed to simplify and organize daily business operations.

It provides a centralized platform where businesses can manage their products, monitor inventory, record sales and purchases, track payments, manage expenses, and generate business reports.

The system also implements role-based access control (RBAC) to ensure that users can access only the modules permitted by their assigned roles.

## Key Features

### 1. Dashboard
- Business overview and summary.
- Total sales and purchases.
- Total expenses.
- Customer and product statistics.
- Low-stock monitoring.
- Recent transaction overview.

### 2. Product & Category Management
- Add, update, and manage products.
- Product SKU management.
- Product categorization.
- Selling and purchase price tracking.
- Activate and deactivate products.

### 3. Sales Management
- Create sales invoices.
- Customer selection.
- Discount and tax calculations.
- Draft and completed sales.
- Automatic inventory deduction.
- Payment status tracking.

### 4. Purchase Management
- Record supplier purchases.
- Purchase invoice management.
- Draft and completed purchases.
- Automatic stock updates.
- Purchase payment tracking.

### 5. Inventory Management
- Real-time stock monitoring.
- Stock adjustments.
- Low-stock identification.
- Automatic stock updates through sales and purchases.

### 6. Customer Management
- Customer registration.
- Contact information management.
- Opening balance tracking.
- Customer records management.

### 7. Supplier Management
- Supplier registration.
- Supplier contact details.
- Opening balance tracking.
- Supplier records management.

### 8. Payment Management
- Customer payments.
- Supplier payments.
- Multiple payment methods.
- Payment references and notes.
- Payment tracking.

### 9. Expense Management
- Record business expenses.
- Update and manage expenses.
- Expense categorization.
- Expense reporting.

### 10. Business Reports
- Daily sales reports.
- Monthly sales reports.
- Purchase reports.
- Expense reports.

### 11. User Authentication & Role-Based Access Control
- Secure user authentication.
- Password hashing.
- User management.
- Role-based permissions.

**Supported Roles:**
- Admin
- Manager
- Sales Staff
- Inventory Staff
- Accountant

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Backend Programming |
| Flask | Web Framework |
| MySQL | Relational Database |
| Flask-SQLAlchemy | ORM & Database Management |
| Flask-Login | User Authentication |
| Flask-WTF | Forms & CSRF Protection |
| Flask-Migrate | Database Migrations |
| HTML5 | Frontend Structure |
| CSS3 | Styling & UI |
| JavaScript | Frontend Interactions |
| Jinja2 | Template Rendering |

## Project Architecture

The project follows a modular Flask application structure using Blueprints.

```text
sales_business_system/
│
├── app/
│   ├── models/
│   ├── routes/
│   ├── templates/
│   ├── static/
│   ├── __init__.py
│   │
│   └── ...
│
├── migrations/
├── backups/
├── config.py
├── run.py
├── requirements.txt
├── .env
├── .gitignore
└── README.md
```

## Installation & Setup

### Prerequisites

- Python 3.10+
- MySQL Server
- Git

### 1. Clone Repository

```bash
git clone https://github.com/YOUR-USERNAME/sales-business-management-system.git
```

```bash
cd sales-business-management-system
```

### 2. Create Virtual Environment

```bash
python -m venv venv
```

Activate on Windows:

```powershell
.\venv\Scripts\Activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure MySQL Database

Create a MySQL database:

```sql
CREATE DATABASE sales_business_db;
```

### 5. Configure Environment Variables

Create a `.env` file in the project root:

```env
SECRET_KEY=your-secret-key
DB_HOST=localhost
DB_NAME=sales_business_db
DB_USER=root
DB_PASSWORD=your-database-password
```

Update the database credentials according to your local MySQL configuration.

### 6. Initialize Database

```bash
flask --app run.py db upgrade
```

### 7. Run Application

```bash
python run.py
```

Open your browser:

```text
http://127.0.0.1:5000
```

Complete the initial admin account setup through the application.

## Security

- Password hashing.
- CSRF protection.
- Login authentication.
- Role-based authorization.
- Environment-based configuration.
- Restricted access to administrative modules.

## Project Goals

This project demonstrates practical implementation of:

- Backend web development.
- Relational database design.
- CRUD operations.
- Database relationships.
- Business logic implementation.
- Inventory and transaction management.
- Authentication and authorization.
- Modular application architecture.

## Future Improvements

- REST API integration.
- Advanced analytics and visualizations.
- Automated invoice PDF generation.
- Cloud deployment.
- Automated database backups.
- Advanced financial reporting.

## Contributors

Developed as a collaborative software development project.

## License

This project is currently developed for educational and portfolio purposes.

---

**Built with Python, Flask & MySQL.**
