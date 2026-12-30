# MediBook — Python full-stack healthcare platform

Doctor appointments, hospitals, medicine ordering, Razorpay payments, patient health records, post-consultation feedback, five role dashboards, and **Siri**, an AI assistant for patients.

| Layer    | Technology |
|----------|------------|
| Frontend | React 18 (Vite), React Router, Axios, tesseract.js (in-browser OCR) |
| Backend  | Python, Django 5.2, Django REST Framework (REST API) |
| Auth     | JWT tokens (djangorestframework-simplejwt) + role-based permissions |
| Database | SQL: SQLite by default (zero setup), MySQL optional |
| Payments | Razorpay Checkout + server-side signature verification, webhooks, refunds |
| AI       | Siri: built-in offline engine, optional Claude (Anthropic API) mode |

All hospitals, doctors, patients and medicine brands in the sample data are **fictional**.

---

## 1. What each user can do

| Role | Logs in to | Can do |
|------|-----------|--------|
| **Patient** | `/dashboard` | Book & pay for appointments, keep a **health profile** (pre-existing conditions such as diabetes/sugar, thyroid, BP…), see prescriptions, **rate a visit** after the consultation, order medicines, follow doctors/hospitals, chat with **Siri** |
| **Doctor** | `/doctor` | See today's / upcoming / past patients with their conditions and allergy alerts, open a consultation, write **diagnosis + prescription**, mark no-shows, see ratings & reviews, change fee / working days / timings |
| **Hospital admin** | `/hospital` | Hospital-wide bookings, revenue, doctor performance table (rating, bookings, revenue), bookings by speciality, edit beds / emergency / contact details |
| **Pharmacy store** | `/store` | Orders queue (To pack → Shipped → Delivered), Rx-check flags, cash-on-delivery collection, inventory with low-stock alerts, edit stock & prices |
| **Platform admin** | `/admin-panel` | Whole-platform KPIs, revenue by source and payment method, 7-day activity, condition prevalence, top-rated doctors, all payments, all accounts by role. Also the full Django admin at `/admin/` |

Each role can only open its own dashboard and only sees its own data (a doctor sees only their own patients, a hospital admin only their own hospital). This is enforced on the server, not just hidden in the UI.

### Features modelled on Practo, 1mg and Apollo 24|7
- **Find a doctor:** sort by rating, fee (low/high) or experience, and filter by **Available today**, fee limit and years of experience. Each card shows the **% of patients who recommend** the doctor, the number of **patient stories** (reviews), and when the doctor is next free (*Available today / tomorrow / Next available Wed, 23 Dec*).
- **Medicine page** (click any medicine): price, MRP and % off, **price per tablet**, delivery date, and **alternatives with the same composition**, cheapest first, with "% cheaper" labels. The demo catalogue includes a few made-up brands (Feverex, Calmora, Allerfree, Gastrowell, Lipistat) so this has something to show.
- **e-Prescription:** after a completed visit, open **View / download e-prescription** from *My health* or *Appointments*. It's a clean printable page with the doctor, patient, diagnosis, ℞ list and advice. **Print / Save as PDF** saves it as a PDF, and **Order these medicines** adds them to the cart.

### Feedback → doctor rating
After the doctor completes the consultation, the patient sees **Rate visit**. They rate the overall experience, the doctor's explanation, the waiting time and the facility, say whether they'd recommend the doctor, and can add a comment. The doctor's public rating is **recalculated automatically** as the average of all reviews, and their review count goes up. Patients appear only as first name + last initial.

### Siri, the patient assistant (bottom-right corner)
- **Which doctor?** "knee pain for a week" → Orthopaedic specialist + top-rated doctors (in your city first) with **Book** buttons.
- **Common medicines:** "fever and headache" → over-the-counter items from our pharmacy with **Add** buttons. Siri:
  - **never** suggests prescription-only medicines;
  - checks the patient's **health profile**: skips ibuprofen with kidney/heart disease, BP or asthma, warns about sugar in cough syrup for diabetics, and skips anything matching a listed **allergy**;
  - gives **no** medicine suggestions for children or pregnancy (sends them to a paediatrician / gynaecologist instead);
  - always adds "use as directed on the pack / ask your pharmacist".
- **Emergencies:** chest pain, breathing trouble, stroke signs, heavy bleeding… → immediate "Call 112 / 108" message plus nearby 24x7 emergency hospitals. Self-harm → Tele-MANAS 14416. These checks run **before** anything else, in both modes.
- **Prescription → cart:** tap 📎 and attach a **photo** or text file of a prescription, or say *"add medicines from my last prescription"*. Siri matches each line to our pharmacy (it handles typos like "Cetrizine"), shows a checklist with quantities, and **Add to cart** adds them all in one tap. Medicines we don't stock are listed separately.
- **Site help & status:** booking, cancelling, refunds, payments, delivery charges, "where is my order?", "when is my next appointment?".
- **Hindi & Telugu:** the 🌐 button in Siri's header picks **Auto / English / हिन्दी / తెలుగు**. In *Auto*, Siri replies in the language you type, in its own script (मुझे बुखार है, నాకు జ్వరం ఉంది) or in English letters (*mujhe bukhar hai*, *naaku jwaram undi*). Emergency checks work in all three languages.
- **Voice:** tap 🎤 and speak (in the selected language). Siri sends what you said and reads the answer aloud. The 🔊 button in the header turns read-aloud on for every reply, and each reply has its own **Listen** button.
- **New chat & Recent chats:** the ✏️ button starts a fresh conversation, and the 🕘 button lists your last 15 chats so you can reopen or delete them. Chats are saved **in this browser only** (per account), not on the server.

Siri runs in two modes:
- **Smart assist (default, no key needed):** a rules engine. Prescription photos are read in the browser with OCR (tesseract.js). It needs internet the first time to download the OCR files, and works best on printed prescriptions.
- **AI mode (optional):** add an Anthropic API key (see §8). Siri then uses Claude for natural conversation and reads **handwritten** prescription photos much better. The AI can only answer through the same database "tools", so it can't invent doctors or medicines.

A sample prescription for testing is in `docs/sample-prescription.png`.

**Voice notes:**
- Voice input works best in **Chrome or Edge** (desktop or Android). Safari supports it on newer iPhones and Macs. Firefox doesn't support it yet, so the 🎤 button shows a message instead.
- The browser asks for **microphone permission** the first time. The page must be opened from `http://localhost` or an `https://` address, or the microphone is blocked.
- Read-aloud uses the voices installed on the device. English always works. Hindi and Telugu voices come with Android and Chrome; on Windows add them under *Settings → Time & language → Speech*. If a voice is missing, Siri tells you and the reply stays on screen.
- The Hindi and Telugu replies were written for this demo. Ask a native speaker to review them before going live.

---

## 2. Install the tools (one time only)

1. **Python 3.10 or newer**: https://www.python.org/downloads/ (on Windows tick **"Add python.exe to PATH"**, then **Install Now**)
2. **Node.js 20 LTS or newer**: https://nodejs.org/ (the **LTS** button)
3. **VS Code**: https://code.visualstudio.com/

Check them in a new terminal: `python --version`, `node --version`, `npm --version` (on Mac use `python3`).

---

## 3. Run the backend (Django), Terminal 1

> **Upgrading from an earlier MediBook version?** The database layout changed. In the `backend` folder, **delete `db.sqlite3`** first, then run the steps below.

Open the `medibook` folder in VS Code → **Terminal → New Terminal**.

**Windows (PowerShell):**
```powershell
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```
**Mac / Linux:**
```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```
`seed_data` creates 7 hospitals, 18 doctors, 21 medicines, **31 demo logins**, ~100 appointments with prescriptions, ~75 reviews, and orders in every state. It prints the logins at the end.

> PowerShell says *"running scripts is disabled"*? Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, type `Y`, then activate again.

**Next time:** `cd backend` → `venv\Scripts\activate` → `python manage.py runserver`
**Reset all demo data:** `python manage.py seed_data --reset`

---

## 4. Run the frontend (React), Terminal 2

Click **+** on the terminal panel for a second terminal:
```
cd frontend
npm install
npm run dev
```
Open **http://localhost:5173**. **Next time:** `cd frontend` → `npm run dev`

---

## 5. Demo accounts

On the login page, **tap any demo account** to log in instantly.

| Role | Username | Password | Notes |
|------|----------|----------|-------|
| Patient | `demo` | `Demo@12345` | Diabetes + thyroid, penicillin allergy, has a visit waiting for feedback |
| Patient | `ravi`, `meena`, `sara` | `Patient@123` | Different conditions (BP & cholesterol / thyroid & asthma / none) |
| Doctor | `dr.vikram` | `Doctor@123` | Every doctor works: `dr.<firstname>` e.g. `dr.ananya`, `dr.priya` |
| Hospital admin | `carewell.admin` | `Hospital@123` | Every hospital: `sunrise.admin`, `greenleaf.admin`, `lotus.admin`, `seaside.admin`, `capital.admin`, `marina.admin` |
| Pharmacy store | `pharmacy` | `Pharmacy@123` | |
| Platform admin | `admin` | `Admin@123` | Also works at http://127.0.0.1:8000/admin/ |

### 10-minute demo script
1. **Patient** `demo` → dashboard → **Rate visit** for Dr. Vikram → submit → his rating updates.
2. Open **Ask Siri** → "I have fever and body pain" → add a medicine → "Add medicines from my last prescription" → **Add to cart**.
3. **Doctors** → book any doctor → pay.
4. Log out → **Doctor** `dr.ananya` (or whichever doctor you booked) → **Upcoming** → open the appointment → see the health profile & allergy alert → write diagnosis + prescription → **Complete consultation**.
5. Log back in as `demo` → the prescription is on the dashboard and **Rate visit** appears.
6. **Pharmacy** `pharmacy` → **Mark as shipped** → **Mark as delivered** (COD cash is recorded as collected).
7. **Hospital admin** `carewell.admin` and **Platform admin** `admin` → see everything reflected.

---

## 6. Razorpay payments (real checkout, test mode)

Without keys, MediBook uses a **simulated** gateway, so everything works for demos. To use the real Razorpay Checkout:

1. Sign up at https://dashboard.razorpay.com (free).
2. At the top of the dashboard, switch to **Test Mode**.
3. Go to **Account & Settings → API Keys → Generate Test Key**. Copy the **Key Id** (`rzp_test_…`) and the **Key Secret**.
4. In the `backend` folder, copy `.env.example` to a new file named **`.env`** and fill in:
   ```
   RAZORPAY_KEY_ID=rzp_test_xxxxxxxxxxxx
   RAZORPAY_KEY_SECRET=xxxxxxxxxxxxxxxxxxxx
   ```
5. Stop the server (**Ctrl + C**) and run `python manage.py runserver` again.
6. Book an appointment → **Pay** → Razorpay's secure window opens. Use the test UPI ID, card or net-banking details from Razorpay's docs page "Test card details" (https://razorpay.com/docs/). No real money moves in test mode.

**How it's secured:**
- The browser only ever gets the **public** Key Id. The secret stays in `.env` on the server, and `.env` is in `.gitignore`.
- After payment, the server **verifies Razorpay's HMAC-SHA256 signature** before confirming a booking or order. A forged or tampered payment is rejected.
- With Razorpay enabled, the "simulated" confirm endpoint is blocked, so the only way to mark something paid is a verified signature.
- Cancelling a paid booking or order **refunds it through the Razorpay API** automatically.
- Card and UPI details never touch MediBook's server.

**Optional webhook** (records the payment even if the patient closes the browser): Razorpay Dashboard → **Webhooks → Add New Webhook** → URL `https://<your-public-url>/api/payments/razorpay/webhook/`, events `payment.captured`, `payment.failed`, `refund.processed`, and a secret. Put that secret in `.env` as `RAZORPAY_WEBHOOK_SECRET=`. Webhooks need a public URL, so use a deployed server or a tunnel such as ngrok while testing.

---

## 7. Health profile fields

Stored per patient (`accounts_healthprofile` table) and shown to doctors at consultation:
- Gender, date of birth, phone, blood group, height, weight → **BMI** (calculated)
- **Pre-existing conditions** (yes/no columns): Diabetes (Sugar), Hypertension (BP), Thyroid disorder, Asthma/COPD, Heart disease, Kidney disease, High cholesterol, Arthritis, plus "other conditions"
- Allergies, current medicines, past surgeries
- Smoking and alcohol habits
- Emergency contact (name, relationship, phone)

New patients are taken to this form right after signing up.

---

## 8. Siri AI mode (optional)

1. Create an API key at https://console.anthropic.com → **API Keys**.
2. Add it to `backend/.env`:
   ```
   ANTHROPIC_API_KEY=sk-ant-...
   ```
3. Restart the server. Siri's header changes from "Smart assist" to "AI".

If the AI service is ever unavailable, Siri falls back to Smart-assist mode automatically. Emergency detection always runs on the built-in rules first. Siri is rate-limited to 30 messages a minute per user (`ASSISTANT_RATE` in `.env`).

> Note: "Siri" is Apple's trademark. It's fine for a college project, but rename her before publishing commercially. The name is set in `backend/assistant/knowledge.py` (`ASSISTANT_NAME`) and `frontend/src/components/siri/SiriWidget.jsx` (`NAME`).

---

## 9. Project structure

```
medibook/
├── backend/
│   ├── .env.example            Razorpay / Anthropic keys template (copy to .env)
│   ├── medibook/               settings.py, urls.py
│   ├── accounts/               User (roles), HealthProfile, role permissions
│   ├── hospitals/              Specialty, Hospital, Doctor, slots, reviews API, seed_data command
│   ├── appointments/           Appointment (+ diagnosis/prescription), Review → doctor rating
│   ├── pharmacy/               Medicine, Cart (+ bulk add), Order
│   ├── payments/               Payment, razorpay_client.py, services.py (paid/refund), webhook, tests
│   ├── dashboards/             Patient / Doctor / Hospital / Store / Platform APIs
│   ├── assistant/              Siri: knowledge.py, engine.py, prescription.py, llm.py, tests
│   └── social/                 Follow doctors & hospitals
├── frontend/src/
│   ├── components/             Navbar, RoleRoute, DashKit, StarRating, PasswordInput, siri/SiriWidget…
│   └── pages/                  public pages + patient/ doctor/ hospital/ store/ admin/
└── docs/sample-prescription.png
```

---

## 10. REST API (main endpoints)

Base URL `http://127.0.0.1:8000/api`. 🔒 = needs a login; the role is shown where only one role is allowed.

| Area | Endpoints |
|------|-----------|
| Auth | `POST auth/register/` · `POST auth/login/` · `POST auth/refresh/` · `GET/PATCH auth/me/` 🔒 |
| Catalogue | `GET specialties/` · `GET hospitals/?search=&city=&specialty=` · `GET hospitals/<id>/` · `GET doctors/?search=&specialty=&city=&sort=rating|fee_low|fee_high|experience&max_fee=&min_experience=&available_today=1` · `GET doctors/<id>/slots/?date=` · `GET doctors/<id>/reviews/` · `GET medicines/?search=&category=` · `GET medicines/<id>/` · `GET medicines/<id>/alternatives/` |
| Patient 🔒 patient | `GET patient/dashboard/` · `GET/PATCH patient/health-profile/` · `GET/POST appointments/` · `POST appointments/<id>/cancel/` · `POST appointments/<id>/review/` · `cart/` (+ `summary/`, `bulk/`, `clear/`) · `POST orders/checkout/` · `POST orders/<id>/cancel/` · `GET/POST follows/…` |
| Payments 🔒 | `POST payments/` (returns Razorpay checkout options) · `POST payments/<id>/verify/` · `POST payments/<id>/failed/` · `POST payments/<id>/confirm/` (COD / demo) · `POST payments/razorpay/webhook/` (Razorpay signature) |
| Doctor 🔒 doctor | `GET doctor/dashboard/` · `GET doctor/appointments/?scope=today\|upcoming\|past` · `GET doctor/appointments/<id>/` · `POST …/<id>/complete/` · `POST …/<id>/no-show/` · `GET/PATCH doctor/settings/` |
| Hospital 🔒 hospital_admin | `GET hospital-admin/dashboard/` · `PATCH hospital-admin/settings/` |
| Store 🔒 pharmacist | `GET store/dashboard/` · `GET store/orders/?status=` · `POST store/orders/<id>/status/` · `GET store/inventory/` · `PATCH store/inventory/<id>/` |
| Platform 🔒 admin | `GET platform/dashboard/` · `GET platform/users/?role=&search=` |
| Siri | `GET assistant/config/` · `POST assistant/chat/` `{message, history, lang?, image?, attachment_text?, use_last_prescription?}` |

---

## 11. Automated tests (49)

```
cd backend
venv\Scripts\activate
python manage.py test
```
The tests cover:
- **Payments:** the simulated gateway; Razorpay order creation, valid vs **tampered signatures**, webhooks and refunds (Razorpay is mocked, so no keys are needed).
- **Bookings & orders:** double-booking protection; cart → checkout → COD → cancel with stock restored.
- **Roles:** each role locked out of the other dashboards; a doctor can't open another doctor's appointments; staff can't book.
- **Consultation & feedback:** book → consult → review → **rating recalculated**.
- **Health profile:** saving it and the BMI calculation.
- **Store:** order status steps and inventory validation.
- **Siri:** emergency triage, allergy and condition filtering, no medicines for children, prescription matching with typos and "x 5 days" not read as a quantity, bulk add to cart, the AI tool loop and fallback (mocked).

---

## 12. Optional: MySQL instead of SQLite

1. Install **MySQL 8** and run `CREATE DATABASE medibook CHARACTER SET utf8mb4;`
2. Add to `backend/.env`:
   ```
   DB_ENGINE=mysql
   DB_NAME=medibook
   DB_USER=root
   DB_PASSWORD=your_mysql_password
   ```
3. `python manage.py migrate` → `python manage.py seed_data` → `python manage.py runserver`

---

## 13. Troubleshooting

| Problem | Fix |
|--------|-----|
| "Cannot reach the server" | Terminal 1 must be running `python manage.py runserver` |
| `no such column` / `no such table` after updating | Delete `backend/db.sqlite3`, then `migrate` + `seed_data` |
| `No module named requests` (or django) | Activate the venv, then `pip install -r requirements.txt` |
| Login works but the page says "account type can't access" | You're logged in with another role; log out and use the right demo account |
| Razorpay window doesn't open | Check the keys in `.env`, restart the server, and make sure you're online (checkout.js loads from Razorpay) |
| "Payment gateway is unavailable" | The server couldn't reach Razorpay: check your internet and keys |
| Siri can't read a photo | Use a clear, well-lit photo of a printed prescription, or type the medicine names. AI mode (§8) reads handwriting much better |
| 🎤 says "microphone blocked" | Click the lock icon in the address bar → allow Microphone, then reload |
| Siri doesn't speak Hindi/Telugu | Your device has no voice for that language; install one (see Siri voice notes in §1) |
| Doctor's "Today" tab is empty | That doctor may not work today (e.g. weekends); check **Upcoming** |

---

## 14. Before going live

- Set `DJANGO_DEBUG=0`, a strong `DJANGO_SECRET_KEY` and `ALLOWED_HOSTS` in `.env`. `ALLOW_EARLY_COMPLETION` turns off automatically. It is only for demos, letting a doctor complete a future-dated appointment.
- Switch Razorpay to **Live** keys only after completing Razorpay's KYC, and set up the webhook.
- Change every demo password, or create real accounts in the Django admin and delete the demo ones.
- Siri gives general guidance only. Have the medicine rules in `assistant/knowledge.py` reviewed by a pharmacist or doctor before real use.
