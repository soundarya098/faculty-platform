# Faculty Recruitment Portal 2026 - Complete Setup Guide

## Overview
This is a production-ready faculty recruitment portal featuring:
- **Faculty Application Portal** with multi-step form
- **Admin Dashboard** for reviewing and managing applications
- **Document Upload** with AWS S3 integration
- **Email Invitations** with nodemailer
- **Secure Login** system with role-based access

---

## Architecture

### Port Assignments
- **Port 3000** - Frontend (Vite Dev Server)
- **Port 5000** - Backend API Server (Express for file uploads & email)
- **Port 8000** - JSON Database Server (json-server for data)

### Technology Stack
- **Frontend:** React 19, Bootstrap 5, React Icons, jsPDF
- **Backend:** Express.js, Nodemailer, Multer, AWS SDK
- **Database:** json-server (local development)
- **Storage:** AWS S3 for file uploads

---

## Prerequisites Installation

### 1. Node.js & npm
- Download from [nodejs.org](https://nodejs.org/)
- Verify installation:
```bash
node --version
npm --version
```

### 2. Required npm Packages
All dependencies are listed in `package.json`. Install with:
```bash
npm install
```

Key packages:
- `express` - Backend API server
- `json-server` - Local database
- `nodemailer` - Email sending
- `axios` - HTTP requests
- `jspdf` - PDF generation
- `aws-sdk` - S3 file uploads

---

## Configuration

### 1. Create Environment File
Copy `.env.example` to `.env` and fill in your configuration:

```bash
cp .env.example .env
```

Edit `.env` with your credentials:
```
# AWS S3 Configuration
AWS_REGION=eu-north-1
S3_BUCKET_NAME=faculty-portal-uploads-2026
AWS_ACCESS_KEY_ID=your_aws_access_key_here
AWS_SECRET_ACCESS_KEY=your_aws_secret_key_here

# Email Configuration (Gmail)
EMAIL_SERVICE=gmail
EMAIL_USER=your-email@gmail.com
EMAIL_PASSWORD=your-app-password-here
```

**For Gmail Setup:**
1. Enable 2-factor authentication on your Gmail account
2. Generate an App Password at https://support.google.com/accounts/answer/185833
3. Use the App Password (not your regular password) in .env

### 2. AWS S3 Setup (Optional)
To enable file uploads to S3:
1. Create AWS account and S3 bucket
2. Generate Access Keys in AWS IAM console
3. Add credentials to `.env`

If not configured, uploads will log to console (development mode).

---

## Running the Application

### Step 1: Start the Database Server (Port 8000)
```bash
npx json-server --watch db.json --port 8000
```
This loads all application data from `db.json`.

### Step 2: Start the Backend Server (Port 5000) - In a NEW terminal
```bash
npm start
```
Or if you have a start script configured:
```bash
node server.js
```

### Step 3: Start the Frontend Server (Port 3000) - In a NEW terminal
```bash
npm run dev
```

### Access the Application
- **Faculty Portal:** http://localhost:5173
- **Admin Panel:** http://localhost:5173 (login as admin)
- **Backend API:** http://localhost:5000
- **Database UI:** http://localhost:8000

---

## Login Credentials

### Default Users (Pre-configured in db.json)

**Admin Account:**
- Email: `admin@univ.edu`
- Password: `admin`

**Faculty Account:**
- Email: `test@univ.edu`
- Password: `123`

### Adding New Faculty Users
1. Login as Admin
2. Go to "Faculty Users" tab
3. Click "Invite New Faculty"
4. Enter email and temporary password
5. An invitation email will be sent (if SMTP configured)
6. Faculty can login with provided credentials

---

## Complete User Flow

### For Faculty Applicants:

1. **Login**
   - Navigate to http://localhost:5173
   - Select "Applicant" tab
   - Enter email and password

2. **Complete Application (8 Steps)**
   - Personal Details
   - Academic Record
   - Publications
   - Employment History
   - Research & Teaching Statements
   - Referees
   - Document Upload (PDF files to S3)
   - Final Review & Submit

3. **Submit Application**
   - Review all details on final page
   - Check the declaration checkbox
   - Click "Final Submission"
   - Data is saved to database and marked as "Pending Review"

4. **Download Application**
   - Click "Download Application" in sidebar
   - Generates professional PDF with all details

---

### For Admin:

1. **Login**
   - Select "Admin" tab
   - Email: `admin@univ.edu` | Password: `admin`

2. **View Dashboard**
   - See statistics (Total, Pending, Accepted, Rejected)
   - View recent submitted applications

3. **Review Applications**
   - Go to "Applications" tab
   - Search by name or email
   - Click eye icon to view full details
   - Accept or Reject applications

4. **Invite Faculty**
   - Go to "Faculty Users" tab
   - Enter email and temporary password
   - Click "Send Invitation"
   - Email with login credentials is sent

---

## API Endpoints

### Database Endpoints (Port 8000)
| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/applications` | Fetch all applications |
| POST | `/applications` | Create new application |
| PUT | `/applications/:id` | Update application |
| PATCH | `/applications/:id` | Update application status |
| GET | `/users` | Fetch all users |
| POST | `/users` | Create new user |

### Backend Endpoints (Port 5000)
| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/upload-doc` | Upload file to S3 |
| POST | `/send-invitation` | Send email invitation |
| GET | `/health` | Health check |

---

## File Structure

```
faculty-platform/
├── src/
│   ├── App.jsx                 # Main application component
│   ├── components/
│   │   ├── PersonalDetails.jsx
│   │   ├── AcademicRecord.jsx
│   │   ├── Publications.jsx
│   │   ├── Employment.jsx
│   │   ├── Research.jsx
│   │   ├── Referees.jsx
│   │   ├── Documents.jsx       # File upload with S3
│   │   ├── ReviewSubmit.jsx
│   │   ├── Dashboard.jsx
│   │   ├── AdminDashboard.jsx
│   │   └── Login.jsx
│   ├── App.css
│   ├── index.css
│   └── main.jsx
├── server.js                   # Express backend server
├── s3Service.js               # AWS S3 upload handler
├── db.json                    # JSON database
├── package.json
├── vite.config.js
└── .env                       # Environment variables
```

---

## Troubleshooting

### Issue: Cannot connect to database (Port 8000)
**Solution:** Ensure json-server is running:
```bash
npx json-server --watch db.json --port 8000
```

### Issue: File upload fails
**Solution:** 
1. Ensure backend server is running on port 5000
2. Check AWS credentials in .env
3. Verify S3 bucket exists and is accessible

### Issue: Email not sending
**Solution:**
1. Verify EMAIL_USER and EMAIL_PASSWORD in .env
2. For Gmail, use App Password (not regular password)
3. Check spam/junk folder
4. Enable "Less secure apps" if not using App Password

### Issue: Application not appearing in Admin Dashboard
**Solution:**
1. Ensure application status is "Pending Review" (not "Draft")
2. Refresh the admin page or restart servers
3. Check db.json to verify application was saved

---

## Production Deployment

### Before Deployment:
1. **Replace json-server** with a real database (PostgreSQL, MongoDB)
2. **Configure SSL/TLS** for HTTPS
3. **Set up environment variables** on production server
4. **Enable CORS** properly (not allow all origins)
5. **Implement authentication** with JWT tokens
6. **Add rate limiting** on API endpoints
7. **Enable logging and monitoring**

### Recommended Services:
- **Frontend:** Netlify, Vercel, AWS Amplify
- **Backend:** AWS EC2, Heroku, Railway
- **Database:** AWS RDS, MongoDB Atlas
- **File Storage:** AWS S3 (already configured)
- **Email:** AWS SES, SendGrid

---

## Key Features Implemented

✅ Multi-step faculty application form  
✅ File upload to AWS S3  
✅ Admin dashboard with statistics  
✅ Application review and acceptance/rejection  
✅ Faculty email invitations with credentials  
✅ PDF download of applications  
✅ Role-based access control (Faculty/Admin)  
✅ Search and filter applications  
✅ Application status tracking  
✅ Form auto-save  

---

## Support & Issues

For technical issues:
1. Check server console logs
2. Open browser developer console (F12)
3. Verify all ports are running correctly
4. Check .env configuration
5. Ensure database has been initialized with db.json

---

## Next Steps for Production

1. Replace json-server with a proper database
2. Implement JWT authentication
3. Add email verification
4. Set up automated backups
5. Add application fee payment (Razorpay/Stripe)
6. Implement interview scheduling
7. Add application timeline/history
8. Set up automatic reminders

---

**Last Updated:** February 4, 2026
**Version:** 1.0.0 - Production Ready
