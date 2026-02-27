# API Reference & Data Structures

## Database Endpoints (Port 8000 - json-server)

### Applications

**GET /applications**
- Fetch all applications
```bash
curl http://localhost:8000/applications
```

**GET /applications/:id**
- Fetch single application
```bash
curl http://localhost:8000/applications/1
```

**POST /applications**
- Create new application
```bash
curl -X POST http://localhost:8000/applications \
  -H "Content-Type: application/json" \
  -d '{
    "formData": {...},
    "academics": [...],
    "publications": [...],
    "employment": [...],
    "referees": [...],
    "submittedAt": "2026-02-04T...",
    "status": "Draft"
  }'
```

**PUT /applications/:id**
- Update entire application
```bash
curl -X PUT http://localhost:8000/applications/1 \
  -H "Content-Type: application/json" \
  -d '{...complete application object...}'
```

**PATCH /applications/:id**
- Update application status
```bash
curl -X PATCH http://localhost:8000/applications/1 \
  -H "Content-Type: application/json" \
  -d '{"status": "Accepted"}'
```

### Users

**GET /users**
- Fetch all users or filter by email/password
```bash
curl "http://localhost:8000/users?email=admin@univ.edu&password=admin"
```

**POST /users**
- Create new user
```bash
curl -X POST http://localhost:8000/users \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newfaculty@univ.edu",
    "password": "temppass123",
    "role": "user",
    "createdAt": "2026-02-04T..."
  }'
```

---

## Backend Endpoints (Port 5000 - Express)

### File Upload

**POST /upload-doc**
- Upload document to S3
```bash
curl -X POST http://localhost:5000/upload-doc \
  -F "document=@/path/to/file.pdf"
```

Response:
```json
{
  "message": "Upload successful",
  "location": "https://bucket.s3.region.amazonaws.com/documents/timestamp-filename.pdf"
}
```

### Email Invitation

**POST /send-invitation**
- Send invitation email to new faculty
```bash
curl -X POST http://localhost:5000/send-invitation \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newfaculty@university.edu",
    "password": "temppass123",
    "loginUrl": "http://localhost:5173"
  }'
```

Response:
```json
{
  "success": true,
  "message": "Invitation sent to newfaculty@university.edu"
}
```

### Health Check

**GET /health**
- Check if backend is running
```bash
curl http://localhost:5000/health
```

Response:
```json
{
  "status": "Backend Server is Running",
  "timestamp": "2026-02-04T12:00:00.000Z"
}
```

---

## Data Structures

### Application Object
```json
{
  "id": "1",
  "formData": {
    "fullName": "John Doe",
    "guardianName": "Jane Doe",
    "email": "john@university.edu",
    "mobile": "9876543210",
    "gender": "Male",
    "category": "General",
    "isDisabled": "No",
    "nationality": "Indian",
    "dob": "1995-06-15",
    "maritalStatus": "Single",
    "currentAddress": "123 Main St, City",
    "permanentAddress": "123 Main St, City",
    "idNumber": "AADHAAR123456",
    "phdTitle": "Research in AI",
    "phdUniv": "University of Tech",
    "phdVivaDate": "2024-12-15",
    "phdStatus": "Awarded",
    "specialization": "Computer Science",
    "researchInterests": "Machine Learning",
    "teachingStatement": "I believe in...",
    "researchStatement": "My research focuses on...",
    "suitabilityStatement": "I am suitable because..."
  },
  "academics": [
    {
      "degree": "B.Tech",
      "univ": "University Name",
      "yearOfPassing": "2023",
      "result": "8.5"
    }
  ],
  "publications": [
    {
      "title": "Research Paper Title",
      "journal": "IEEE",
      "year": "2024",
      "impact": "5.2"
    }
  ],
  "employment": [
    {
      "org": "Company Name",
      "post": "Senior Developer",
      "from": "2023-06-01",
      "to": "2024-12-31"
    }
  ],
  "referees": [
    {
      "name": "Prof. X",
      "designation": "Professor",
      "org": "University",
      "email": "prof@univ.edu",
      "phone": "9876543210"
    }
  ],
  "submittedAt": "2026-02-04T10:30:00.000Z",
  "status": "Pending Review",
  "isSubmitted": true
}
```

### User Object
```json
{
  "id": "admin-user",
  "email": "admin@univ.edu",
  "password": "admin",
  "role": "admin",
  "name": "Administrator",
  "createdAt": "2026-01-01T00:00:00.000Z"
}
```

---

## Application Status Values

| Status | Description |
|--------|-------------|
| `Draft` | Application not yet submitted by faculty |
| `Pending Review` | Submitted and waiting for admin review |
| `Accepted` | Approved by admin |
| `Rejected` | Not approved by admin |

---

## Form Fields Reference

### Personal Details (Step 1)
- Full Name (required)
- Guardian Name
- Email (required, validated)
- Mobile Number (required)
- Date of Birth
- Gender
- Marital Status
- Nationality
- Category (General, OBC, SC, ST, EWS)
- Person with Disability
- ID Number (Aadhar/Passport)
- Current Address
- Permanent Address
- Passport Photo (file)

### Academic Record (Step 2)
- Degree (B.Tech, M.Tech, PhD, etc.)
- University/Board
- Year of Passing
- Result (% or CGPA)
- PhD Title
- PhD University
- PhD Viva Date
- PhD Status (Awarded, Submitted, Ongoing)

### Publications (Step 3)
- Paper Title
- Journal Name
- Year
- Impact Factor/DOI

### Employment (Step 4)
- Organization
- Designation/Post
- From Date
- To Date

### Research & Teaching (Step 5)
- Area of Specialization
- Detailed Research Interests
- Research Statement
- Teaching Statement
- Suitability Statement

### Referees (Step 6)
- Three referee slots, each with:
  - Name
  - Designation
  - Organization
  - Email
  - Phone Number

### Documents (Step 7)
- 10th Class Marksheet
- 12th Class Marksheet
- UG Degree & Marksheet
- PG Degree & Marksheet
- PhD Degree/Certificate
- CV
- Experience Certificates
- Identity Proof

### Review & Submit (Step 8)
- Declaration Checkbox (required to submit)
- Submit Button (only enabled after checkbox)
- Save Draft Button
- Download PDF Button

---

## Error Codes & Messages

| Error | Status | Solution |
|-------|--------|----------|
| Cannot connect to database | Port 8000 not running | Start json-server |
| File upload failed | Backend not responding | Check port 5000 |
| Invalid credentials | 401 Unauthorized | Verify email/password in db.json |
| Email send failed | SMTP not configured | Check .env file |
| S3 upload error | AWS credentials invalid | Verify AWS credentials |

---

## Development Notes

### Default Test Data (db.json)
- Admin User: `admin@univ.edu` / `admin`
- Faculty User: `test@univ.edu` / `123`
- Sample Application: `id: "1"` with complete sample data

### Port Configuration
- Frontend: 3000 or 5173 (Vite)
- Backend: 5000 (Express)
- Database: 8000 (json-server)

### Environment Variables Required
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

## Common Integration Points

### Login Flow
1. Frontend sends email + password to `/users` (Port 8000)
2. json-server returns matching user
3. Frontend sets role and navigates accordingly

### Application Submission Flow
1. All form data collected in App.jsx state
2. Files uploaded to S3 via Port 5000 `/upload-doc`
3. Complete application data sent to Port 8000 `/applications` with status "Pending Review"
4. Admin Dashboard queries Port 8000 for applications
5. Admin can update status via PATCH to Port 8000

### Email Invitation Flow
1. Admin enters email + password
2. Frontend sends to Port 5000 `/send-invitation`
3. Backend generates HTML email
4. Email sent via nodemailer/SMTP
5. User account created in Port 8000 `/users`

---

**Last Updated:** February 4, 2026
