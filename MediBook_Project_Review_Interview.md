# MediBook - Project Review and Interview Preparation

## 1. One-minute project introduction

MediBook is a full-stack healthcare platform built with React and Django REST Framework. It allows patients to find doctors and hospitals, book and pay for appointments, maintain a health profile, receive prescriptions and feedback, order medicines, and use a patient assistant. The project has five roles: patient, doctor, hospital administrator, pharmacist, and platform administrator.

Use this introduction:

> MediBook is a full-stack healthcare management application. The React frontend communicates with a Django REST API through Axios. Django REST Framework handles authentication, permissions and business logic, and the database stores users, doctors, hospitals, appointments, prescriptions, medicines, orders and payments. The system supports role-based dashboards, JWT authentication, Razorpay test payments, prescription OCR, and an optional AI assistant. SQLite is used by default, and MySQL is supported as an optional database.

## 2. Technologies used

### Frontend

| Technology | Use in the project |
|---|---|
| React 18 | Builds the reusable UI and SPA components |
| JavaScript (JSX) | Frontend application code |
| Vite 5 | Development server and production build tool |
| React Router DOM 6 | Page navigation and protected routes |
| Axios 1 | Sends HTTP requests to the Django API and handles JWT refresh |
| React Context API | Stores authentication and cart state |
| localStorage | Stores JWT access/refresh tokens and Siri chat history |
| CSS | Custom application styling |
| Tesseract.js 5 | In-browser OCR for reading uploaded prescription images |
| Web Speech API | Voice input and text-to-speech for Siri |

### Backend

| Technology | Use in the project |
|---|---|
| Python | Backend programming language |
| Django 5.2 | Web framework, ORM, migrations, authentication and admin panel |
| Django REST Framework 3 | REST API, viewsets, serializers and permissions |
| Simple JWT | Access and refresh token authentication |
| django-cors-headers | Allows the React development server to call the Django API |
| PyMySQL | Optional MySQL database driver |
| Requests | External HTTP calls to services such as Razorpay or Anthropic |

### Database and external services

| Item | Detail |
|---|---|
| Default database | SQLite, stored in `backend/db.sqlite3` |
| Optional database | MySQL 8, with `utf8mb4` character set |
| Database access | Django ORM, migrations and model relationships |
| Payment gateway | Razorpay Checkout in test mode |
| Payment security | HMAC-SHA256 signature verification and webhook support |
| AI assistant | Anthropic Claude API in optional AI mode |
| Default assistant | Built-in offline rules engine |

## 3. Frontend and backend responsibilities

### Frontend responsibilities

- Renders public pages and role dashboards.
- Displays doctors, hospitals, medicines and their details.
- Sends login and registration requests.
- Stores access and refresh JWTs in `localStorage`.
- Adds the access token to API requests through an Axios interceptor.
- Automatically refreshes an expired access token once.
- Protects routes using `ProtectedRoute` and `RoleRoute`.
- Redirects users to dashboards according to their role.
- Maintains the shopping cart.
- Provides prescription PDF/print pages.
- Reads prescription images in the browser with Tesseract.js.
- Supports Siri voice input, text-to-speech and English/Hindi/Telugu responses.

### Backend responsibilities

- Stores application data in SQL tables.
- Exposes REST API endpoints.
- Validates and serializes request data.
- Authenticates users with JWT.
- Applies role permissions and object-level access checks.
- Creates appointments and prevents double booking.
- Calculates doctor ratings from patient reviews.
- Tracks medicine stock and order status.
- Processes COD and Razorpay payments.
- Verifies payment signatures and refunds.
- Provides patient, doctor, hospital, store and platform dashboards.
- Processes Siri messages and prescription text.
- Detects emergency conditions before normal AI or rules-engine responses.

## 4. System architecture

```text
Browser / React SPA
        |
        | HTTP JSON requests with Authorization: Bearer <JWT>
        v
Django REST API
        |
        | Django ORM
        v
SQLite database (default) / MySQL (optional)
```

Supporting integrations:

```text
Frontend Tesseract.js ---- reads prescription image
Backend Razorpay -------- creates and verifies payments
Backend Anthropic -------- optional natural-language assistant
Browser Speech API ------ voice input and speech output
```

## 5. Project structure

```text
medibook/
|-- backend/
|   |-- medibook/        Django settings and main URLs
|   |-- accounts/        Custom user and health profile
|   |-- hospitals/       Specialties, hospitals and doctors
|   |-- appointments/    Appointments and reviews
|   |-- pharmacy/        Medicines, cart and orders
|   |-- payments/        Payments, Razorpay and refunds
|   |-- dashboards/      Role-specific dashboard APIs
|   |-- social/          Doctor and hospital follow records
|   |-- assistant/       Siri rules, AI, OCR and internationalization
|   |-- db.sqlite3       Default SQLite database
|-- frontend/src/
|   |-- components/      Shared UI components
|   |-- context/         Authentication and cart context
|   |-- pages/           Public and role-specific pages
|   |-- api.js           Axios configuration and JWT handling
|   |-- App.jsx          Frontend routes
|-- docs/                Sample prescription image
|-- README.md
```

## 6. User roles

| Role | Main dashboard | Main permissions |
|---|---|---|
| Patient | `/dashboard` | Book appointments, pay, manage health profile, order medicines, write feedback and follow doctors/hospitals |
| Doctor | `/doctor` | View own patients and appointments, complete consultations, add diagnosis/prescription and update settings |
| Hospital administrator | `/hospital` | View hospital booking, revenue and doctor performance data, and edit hospital settings |
| Pharmacist | `/store` | Manage order status and medicine inventory |
| Platform administrator | `/admin-panel` | View platform KPIs, accounts, payments and revenue |

Frontend route guards provide UI protection, but the server permissions are the real security boundary.

## 7. Database and MySQL details

The project uses SQLite by default. The database engine is configured in `backend/medibook/settings.py`.

- Default: `django.db.backends.sqlite3`
- Database file: `backend/db.sqlite3`
- Optional: `django.db.backends.mysql`
- Optional MySQL driver: PyMySQL
- Default optional database name: `medibook`
- Default port: `3306`
- Character set: `utf8mb4`

To switch to MySQL:

```text
DB_ENGINE=mysql
DB_NAME=medibook
DB_USER=root
DB_PASSWORD=<password>
DB_HOST=127.0.0.1
DB_PORT=3306
```

Create the MySQL database:

```sql
CREATE DATABASE medibook CHARACTER SET utf8mb4;
```

Then run migrations and seed data.

## 8. Main database tables and relationships

### Accounts

**accounts.User**

- Extends Django's `AbstractUser`.
- Stores username, name, email, password, phone, role, address and date of birth.
- The hospital field belongs only to hospital administrators.
- Roles: patient, doctor, hospital_admin, pharmacist, and admin.

**accounts.HealthProfile**

- One-to-one relationship with `User`.
- Stores gender, blood group, height, weight, conditions, allergies, medicines, surgeries, smoking, alcohol and emergency contact.
- BMI is calculated from height and weight.
- One health profile belongs to one patient.

### Hospitals

**hospitals.Specialty**

- Stores speciality names and descriptions.
- Many hospitals can have many specialties.

**hospitals.Hospital**

- Stores name, city, address, contact details, rating, beds and emergency availability.
- Has a many-to-many relationship with specialties.

**hospitals.Doctor**

- One-to-one relationship with a doctor user account, but a user account is optional.
- Foreign key to a hospital and speciality.
- Stores qualification, experience, fee, rating, review count, working days and consultation time slots.

### Appointments

**appointments.Appointment**

- Foreign key to patient and doctor.
- Stores date, time, reason, status and fee.
- Stores diagnosis, prescription, doctor advice and completion date.
- `pending_payment` and `confirmed` appointments block a doctor's time slot.

**appointments.Review**

- One-to-one relationship with an appointment.
- Stores overall, explanation, waiting and facility ratings plus recommendation and comments.
- Saving or deleting a review recalculates the doctor's average rating and review count.

### Pharmacy

**pharmacy.MedicineCategory**

- Stores medicine category and icon.

**pharmacy.Medicine**

- Foreign key to category.
- Stores name, manufacturer, composition, pack size, price, MRP, stock and prescription requirement.

**pharmacy.CartItem**

- Foreign key to user and medicine.
- Stores quantity and prevents duplicate medicine entries for the same user.

**pharmacy.Order**

- Foreign key to the patient.
- Stores address, phone, subtotal, delivery fee, total and status.

**pharmacy.OrderItem**

- Foreign key to order and medicine.
- Stores medicine name, quantity and price as snapshots so later catalogue changes do not alter old orders.

### Payments

**payments.Payment**

- Foreign key to the user.
- Can refer to an appointment or an order.
- Stores amount, gateway, method, status, transaction ID and timestamps.
- Stores Razorpay order ID, payment ID, signature and refund ID.
- Card details and UPI secrets are not stored on MediBook.

### Social

**social.Follow**

- Foreign key to the user.
- Optional foreign key to a doctor or hospital.
- A database constraint requires exactly one valid target.

## 9. Main relationships

```text
User 1 -- 1 HealthProfile
User 1 -- * Appointment as patient
Doctor 1 -- * Appointment
Hospital 1 -- * Doctor
Specialty 1 -- * Doctor
Hospital * -- * Specialty
Appointment 1 -- 1 Review
User 1 -- * CartItem
Medicine 1 -- * CartItem
User 1 -- * Order
Order 1 -- * OrderItem
Medicine 1 -- * OrderItem
User 1 -- * Payment
Payment * -- 1 Appointment or Order
User 1 -- * Follow
Doctor or Hospital 1 -- * Follow
```

## 10. Authentication flow

1. The user sends username and password to `/api/auth/login/`.
2. Django Simple JWT creates an access token and refresh token.
3. React stores both tokens in `localStorage`.
4. Axios adds the access token as `Authorization: Bearer <token>`.
5. Django verifies the token and identifies the user.
6. DRF permission classes and role checks control access.
7. If the access token expires, Axios calls `/api/auth/refresh/`.
8. The new access token is saved and the failed request is retried.

JWT access tokens last two hours and refresh tokens last seven days in the current configuration.

## 11. Booking and payment flow

1. Patient selects a doctor and date.
2. Backend generates available slots.
3. Existing `pending_payment` and `confirmed` appointments block those slots.
4. Patient creates an appointment.
5. Backend creates a payment record.
6. Without keys, the project uses a simulated payment.
7. With Razorpay test keys, the frontend opens Razorpay Checkout.
8. The server verifies the HMAC-SHA256 signature.
9. Only after successful verification are the payment and appointment confirmed.
10. On cancellation or refund, appointment and payment statuses are updated.

## 12. Pharmacy order flow

1. Patient adds medicines to the cart.
2. Cart calculates subtotal.
3. Delivery is free at or above ₹499; otherwise it is ₹40.
4. Checkout creates an order and order items.
5. Order item values are snapshots of medicine name and price.
6. Payment can be COD or Razorpay.
7. Pharmacist changes order status: placed, shipped or delivered.
8. Stock is reduced and cancellation logic restores stock where required.

## 13. Siri assistant

Siri has two modes:

- **Smart assist:** a deterministic rules engine that requires no AI API key.
- **AI mode:** Anthropic Claude, used only after emergency rules run.

Key capabilities:

- Suggests specialties and doctors.
- Suggests pharmacy medicines but excludes prescription-only medicines.
- Checks allergies and health conditions.
- Gives emergency and call-112/108 messages first.
- Extracts text from prescription images with Tesseract.js.
- Can match prescription names to the medicine catalogue.
- Supports English, Hindi and Telugu.
- Supports microphone input and speech output.
- Is limited to 30 requests per minute per user.
- Siri chat history is saved in the browser, not in a database table.

The AI mode may only answer through database-backed tools and cannot invent catalogue entries. If Anthropic is unavailable, the system falls back to the built-in engine.

## 14. Main REST API areas

Base URL: `http://127.0.0.1:8000/api`

| Area | Examples |
|---|---|
| Authentication | register, login, refresh, current user |
| Catalogue | specialties, hospitals, doctors, slots, reviews, medicines, alternatives |
| Patient | dashboard, health profile, appointments, cart, orders, follows |
| Payments | create, verify, failed, confirm, Razorpay webhook |
| Doctor | dashboard, appointments, complete, no-show, settings |
| Hospital | dashboard and hospital settings |
| Store | dashboard, orders, status, inventory |
| Platform | dashboard and user management |
| Assistant | configuration and chat |

## 15. Security and validation

- JWT authentication.
- Server-side role permissions.
- Backend object access control.
- Password validation and Django password hashing.
- CORS restricted to the Vite frontend origins.
- Razorpay secret is stored in `backend/.env`, not in React.
- HMAC-SHA256 payment signature verification.
- CSRF protection is enabled in Django.
- Escaping and ORM queries help reduce injection risks.
- Chat image size is limited to approximately 5 MB.
- Assistant messages are length-limited and rate-limited.
- Siri emergency checks run before AI output.

Before real deployment: change the secret key, set `DEBUG=0`, configure allowed hosts, replace demo passwords, use live Razorpay keys only after KYC, and have healthcare rules medically reviewed.

## 16. Automated tests

The README documents 49 automated tests. They cover:

- Simulated and Razorpay payments.
- Valid and tampered payment signatures.
- Refunds and webhooks.
- Double bookings.
- Cart, checkout, COD and stock restoration.
- Role-based dashboard access.
- Doctor access restrictions.
- Consultation, prescription and feedback.
- Doctor rating recalculation.
- Health profile and BMI.
- Store order status and inventory.
- Siri emergency detection, allergy and condition filtering.
- Prescription matching and bulk cart addition.
- AI tool loop and fallback.

## 17. Frequently asked questions and answers

### 1. What is your project?

MediBook is a full-stack healthcare platform for doctor appointments, hospital discovery, medicine ordering, payments, patient health profiles and role-based dashboards.

### 2. Why did you use React?

React provides reusable components, fast client-side navigation, and state management with Context and hooks. Vite provides fast development and build support.

### 3. Why did you use Django?

Django provides authentication, ORM, migrations, admin, security features and a structured MVC-style architecture. Django REST Framework makes it easy to build JSON APIs.

### 4. What is frontend in this project?

The frontend is the React application inside `frontend/src`. It renders pages, captures user input, calls APIs and handles navigation.

### 5. What is backend in this project?

The backend is the Django project inside `backend`. It validates requests, applies business rules, controls permissions and communicates with the database.

### 6. What database is used?

SQLite is used by default because it requires no separate server. MySQL 8 is supported using environment variables and PyMySQL.

### 7. What are the main database tables?

The main custom tables are User, HealthProfile, Specialty, Hospital, Doctor, Appointment, Review, MedicineCategory, Medicine, CartItem, Order, OrderItem, Payment and Follow.

### 8. How are tables related?

Foreign keys connect users, doctors, appointments, medicines and orders. A patient has one health profile. A doctor belongs to a hospital and specialty. An appointment can have one review. Orders contain order items.

### 9. How does authentication work?

Login returns JWT access and refresh tokens. The frontend stores them, sends the access token with API calls, and refreshes it automatically when it expires.

### 10. What is the difference between access and refresh tokens?

The access token is used for API requests and has a short lifetime. The refresh token is used to obtain a new access token after expiry.

### 11. How is role-based authorization implemented?

The user model stores a role. Frontend routes use role guards, and Django permission classes, custom views and server-side checks restrict operations to the correct role.

### 12. Can frontend role guards alone secure the project?

No. Frontend guards improve navigation and user experience, but backend authorization is required because API calls can be made directly.

### 13. How does the system prevent double booking?

The backend checks active appointments in `pending_payment` and `confirmed` statuses for the selected doctor, date and time. The project also validates the action on the server.

### 14. How do doctors receive patient medical information?

Doctors can open their own appointments and view the patient health profile. It shows conditions and allergy alerts.

### 15. How is the doctor rating calculated?

The `Review` model calculates the average of all overall ratings and the review count. The doctor record is updated whenever a review is added or deleted.

### 16. How are medicine alternatives selected?

The medicine composition is normalized into a key. Medicines with the same composition are returned as alternatives and sorted by price in the frontend.

### 17. How does COD payment work?

COD creates a payment with the `cod_pending` status. Pharmacy staff record collection after delivery or status completion.

### 18. How is Razorpay payment secured?

Razorpay Checkout collects payment details on Razorpay's secure page. The backend receives a payment ID and signature and verifies HMAC-SHA256 using the secret key before confirming the payment.

### 19. Why is no real card or UPI data stored?

Sensitive payment details are collected by Razorpay. MediBook stores gateway IDs, status and transaction metadata.

### 20. How do refunds work?

Paid appointment or order cancellations call the refund service. The refund status and refund ID are recorded through the payment model.

### 21. What is REST API?

A REST API is an interface that uses HTTP methods and JSON resources to let the frontend communicate with backend services.

### 22. What HTTP methods are used?

GET reads data, POST creates data, PATCH updates data, and DELETE removes data where supported.

### 23. What is serialization?

Serialization converts Django model objects to JSON for responses and converts incoming JSON into validated Python/Django objects.

### 24. What is Django ORM?

ORM means Object-Relational Mapping. It lets Python code query and update SQL tables using model classes instead of most raw SQL.

### 25. What is a migration?

A migration records database schema changes such as creating tables or adding fields. Django applies migrations in order.

### 26. Why use environment variables?

Environment variables keep secrets and deployment-specific settings outside source code. Keys include Razorpay keys, Anthropic keys and database settings.

### 27. What happens if the AI assistant is unavailable?

The backend catches the AI error and falls back to the built-in rules engine.

### 28. How does prescription OCR work?

Tesseract.js reads a prescription image in the browser. The extracted text is sent to the backend or processed in the assistant engine for medicine matching.

### 29. What languages does Siri support?

The assistant supports automatic language detection plus English, Hindi and Telugu.

### 30. How are emergency messages handled?

Emergency detection runs first, before normal assistant or AI processing. It provides immediate advice and emergency contact numbers.

### 31. What challenges did you face?

Explain these actual project challenges:

- Keeping JWT authentication and access-token refresh reliable.
- Implementing role-specific server authorization.
- Preventing overlapping appointments.
- Recalculating ratings and handling reviews.
- Validating payment signatures.
- Restoring stock on cancellations.
- Matching prescription text with catalogue names.
- Handling unavailable AI and OCR cases.

### 32. What improvements would you add?

- Deploy the project to a cloud server.
- Add PostgreSQL or managed MySQL.
- Add Redis caching and rate limiting.
- Add refresh-token rotation and token blacklisting.
- Add email or SMS notifications.
- Add hospital location maps.
- Add appointment reminders.
- Add stronger prescription validation and audit logs.
- Add automated CI/CD and end-to-end tests.
- Move chat history to a secure server-side, role-controlled store.
- Improve encryption and privacy controls for health data.

## 18. Short demo script

1. Open the patient demo account.
2. Show the dashboard and health profile.
3. Find a doctor and explain the available slots.
4. Book and pay using simulated or Razorpay test mode.
5. Log in to doctor account.
6. Open the appointment, show health/allergy information and complete the consultation.
7. Add diagnosis and prescription.
8. Log back in as patient.
9. Open the prescription and submit a review.
10. Show that the doctor's public rating changes.
11. Add medicines to the cart and place an order.
12. Log in as pharmacist and update order status.
13. Show hospital and platform administrator dashboards.
14. Demonstrate Siri emergency, doctor, medicine and prescription features.

## 19. Demo accounts

| Role | Username | Password |
|---|---|---|
| Patient | `demo` | `Demo@12345` |
| Doctor | `dr.vikram` | `Doctor@123` |
| Hospital administrator | `carewell.admin` | `Hospital@123` |
| Pharmacist | `pharmacy` | `Pharmacy@123` |
| Platform administrator | `admin` | `Admin@123` |

## 20. How to run

Backend:

```powershell
cd C:\final\medibook\backend
venv\Scripts\activate
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Frontend:

```powershell
cd C:\final\medibook\frontend
npm install
npm run dev
```

Open:

- Frontend: `http://localhost:5173`
- Backend API: `http://127.0.0.1:8000/api`
- Django admin: `http://127.0.0.1:8000/admin/`
