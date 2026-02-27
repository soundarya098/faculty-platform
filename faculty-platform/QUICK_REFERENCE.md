# 🚀 Quick Reference Card - Faculty Portal

## QUICK START (Windows)
```batch
start-all-servers.bat
```

## QUICK START (Linux/Mac)
```bash
chmod +x start-all-servers.sh
./start-all-servers.sh
```

## MANUAL START (3 Terminals)
```bash
# Terminal 1
npx json-server --watch db.json --port 8000

# Terminal 2
node server.js

# Terminal 3
npm run dev
```

---

## LOGIN CREDENTIALS
| User | Email | Password |
|------|-------|----------|
| Admin | admin@univ.edu | admin |
| Faculty | test@univ.edu | 123 |

---

## URLS
| Component | URL |
|-----------|-----|
| Frontend | http://localhost:5173 |
| Database UI | http://localhost:8000 |
| API Server | http://localhost:5000 |

---

## KEY FILES
| File | Purpose |
|------|---------|
| src/App.jsx | Main application logic |
| src/components/ | UI components |
| server.js | Backend API |
| db.json | Database |
| .env | Configuration |

---

## IMPORTANT PORTS
- **3000/5173** - Frontend (Vite)
- **5000** - Backend (Express)
- **8000** - Database (json-server)

---

## MAKE CHANGES TO
| Task | File |
|------|------|
| Add form field | src/components/*.jsx |
| Fix API | src/App.jsx or components |
| Add endpoint | server.js |
| Change UI | src/*.css |

---

## INSTALL NEW PACKAGE
```bash
npm install package-name
```

---

## TROUBLESHOOTING
| Problem | Solution |
|---------|----------|
| Port in use | Kill process: `lsof -i :8000 \| grep LISTEN \| awk '{print $2}' \| xargs kill -9` |
| npm error | Delete node_modules: `rm -rf node_modules && npm install` |
| Can't login | Check db.json users collection |
| No database | Check json-server running on 8000 |

---

## FILE UPLOAD FLOW
1. User selects PDF
2. Frontend POST to `http://localhost:5000/upload-doc`
3. S3 receives file (if configured)
4. URL saved to formData
5. Submitted with application

---

## APPLICATION SUBMISSION FLOW
1. User completes 7 steps
2. Reaches Final Review page
3. Checks declaration
4. Clicks Submit
5. Data POSTed to `http://localhost:8000/applications`
6. Status set to "Pending Review"
7. Admin sees it immediately

---

## ADMIN INVITE FLOW
1. Admin enters email + password
2. Frontend POST to `http://localhost:5000/send-invitation`
3. Email sent via nodemailer
4. User created in `http://localhost:8000/users`
5. New faculty can login

---

## ENVIRONMENT VARIABLES (.env)
```
AWS_REGION=eu-north-1
S3_BUCKET_NAME=faculty-portal-uploads-2026
AWS_ACCESS_KEY_ID=xxxxx
AWS_SECRET_ACCESS_KEY=xxxxx
EMAIL_SERVICE=gmail
EMAIL_USER=your-email@gmail.com
EMAIL_PASSWORD=your-app-password
```

---

## COMMON TASKS

**Check backend health:**
```bash
curl http://localhost:5000/health
```

**View all applications:**
```bash
curl http://localhost:8000/applications
```

**View all users:**
```bash
curl http://localhost:8000/users
```

**Create test user:**
```bash
curl -X POST http://localhost:8000/users \
  -H "Content-Type: application/json" \
  -d '{"email":"test@test.com","password":"123","role":"user"}'
```

---

## CODE SNIPPETS

### Fetch applications (Frontend)
```jsx
const [apps, setApps] = useState([]);
useEffect(() => {
  fetch('http://localhost:8000/applications')
    .then(r => r.json())
    .then(data => setApps(data));
}, []);
```

### Send email (Backend)
```js
const mailOptions = {
  from: process.env.EMAIL_USER,
  to: email,
  subject: 'Subject',
  html: '<html>Content</html>'
};
await transporter.sendMail(mailOptions);
```

### Update application status
```bash
curl -X PATCH http://localhost:8000/applications/1 \
  -H "Content-Type: application/json" \
  -d '{"status":"Accepted"}'
```

---

## KEY COMPONENTS STRUCTURE

```
App.jsx (main state)
  ├─ PersonalDetails.jsx
  ├─ AcademicRecord.jsx
  ├─ Publications.jsx
  ├─ Employment.jsx
  ├─ Research.jsx
  ├─ Referees.jsx
  ├─ Documents.jsx (S3 upload)
  ├─ ReviewSubmit.jsx (final review)
  ├─ Dashboard.jsx (faculty view)
  ├─ AdminDashboard.jsx (admin view)
  └─ Login.jsx (authentication)
```

---

## STATE MANAGEMENT
```jsx
const [formData, setFormData] = useState({...})
const [academics, setAcademics] = useState([...])
const [publications, setPublications] = useState([...])
const [employment, setEmployment] = useState([...])
const [referees, setReferees] = useState([...])
const [currentStep, setCurrentStep] = useState(0)
const [isSubmitted, setIsSubmitted] = useState(false)
```

---

## DATA SAVED LOCATIONS
| Data | Location |
|------|----------|
| Applications | db.json > applications |
| Users | db.json > users |
| Uploaded files | AWS S3 bucket |
| S3 URLs | db.json > applications > formData |

---

## RESPONSE TIMES
- Login: < 100ms
- List applications: < 200ms
- Submit application: < 500ms
- Upload file: 1-5s (depends on size & internet)
- Send email: 2-5s

---

## LIMITS & CONSTRAINTS
| Item | Limit |
|------|-------|
| File size | 5MB (configurable) |
| File type | PDF only |
| File count | 8 documents |
| Application timeout | 30 minutes (no save)
| Concurrent users | Limited by server |

---

## DOCUMENTATION
- **SETUP_GUIDE.md** - Complete setup
- **PRODUCTION_CHECKLIST.md** - Quality checks
- **API_REFERENCE.md** - API details
- **FINAL_SUMMARY.md** - What was done

---

**Last Updated:** February 4, 2026
**Quick Reference Version:** 1.0
