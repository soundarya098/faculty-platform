import 'dotenv/config';
import express from 'express';
import multer from 'multer';
import cors from 'cors';
import nodemailer from 'nodemailer';
import axios from 'axios';
import bcrypt from 'bcryptjs';

const app = express();


// Middleware
app.use(cors({
    origin: ['http://localhost:5173', 'http://127.0.0.1:5173'],
    credentials: true
}));
app.use(express.json());

const upload = multer();

app.get('/', (req, res) => {
    res.send('Backend Server is Live and Running!');
});


// Email Service Setup (for future integration with admin panel)
const transporter = nodemailer.createTransport({
    service: process.env.EMAIL_SERVICE || 'gmail',
    auth: {
        user: process.env.EMAIL_USER,
        pass: process.env.EMAIL_PASSWORD
    }
});

// Health check endpoint
app.get('/health', (req, res) => {
    res.json({ status: 'Backend Server is Running', timestamp: new Date() });
});

// Send Invitation Email Endpoint
app.post('/send-invitation', async (req, res) => {
    try {
        const { email, password, loginUrl } = req.body;

        if (!email || !password) {
            return res.status(400).json({ error: "Email and password are required" });
        }

        const mailOptions = {
            from: process.env.EMAIL_USER,
            to: email,
            subject: 'Faculty Portal - Your Invitation & Login Credentials',
            html: `
                <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                    <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 30px; text-align: center; border-radius: 10px 10px 0 0;">
                        <h2 style="margin: 0;">Faculty Recruitment Portal 2026</h2>
                        <p style="margin: 5px 0 0 0; opacity: 0.9;">Your account has been created</p>
                    </div>
                    <div style="background: #f9f9f9; padding: 30px; border-radius: 0 0 10px 10px;">
                        <p style="color: #333; font-size: 14px;">Dear Faculty Member,</p>
                        <p style="color: #666; font-size: 14px; line-height: 1.6;">
                            Welcome to the Faculty Recruitment Portal 2026! Your account has been created and is ready to use. 
                            Please use the credentials below to login and complete your application.
                        </p>
                        
                        <div style="background: white; border: 2px solid #667eea; padding: 20px; margin: 20px 0; border-radius: 5px;">
                            <p style="margin: 0 0 10px 0; color: #666; font-size: 12px;">LOGIN CREDENTIALS:</p>
                            <p style="margin: 5px 0; color: #333;"><strong>Email:</strong> ${email}</p>
                            <p style="margin: 5px 0; color: #333;"><strong>Password:</strong> ${password}</p>
                            <p style="margin: 10px 0 0 0; color: #999; font-size: 12px;">⚠️ Please change your password after first login</p>
                        </div>
                        
                        <p style="text-align: center; margin: 20px 0;">
                            <a href="${loginUrl}" style="background: #667eea; color: white; padding: 12px 30px; text-decoration: none; border-radius: 5px; display: inline-block;">
                                Login to Portal
                            </a>
                        </p>
                        
                        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
                        
                        <p style="color: #999; font-size: 12px; line-height: 1.6;">
                            <strong>Important Notes:</strong><br>
                            • Complete all sections of your application to be considered for the position<br>
                            • Ensure all uploaded documents are in PDF format<br>
                            • The application deadline is March 15, 2026<br>
                            • For technical support, contact admin@university.edu
                        </p>
                        
                        <p style="color: #999; font-size: 12px; text-align: center; margin-top: 30px;">
                            This is an automated email. Please do not reply to this email address.
                        </p>
                    </div>
                </div>
            `
        };

        // Hash password and save user in dev DB (json-server)
        const hashed = bcrypt.hashSync(password, 8);
        const userPayload = {
            email,
            password: hashed,
            role: 'user',
            createdAt: new Date().toISOString(),
            invitationSent: true
        };

        // Save to Django (instead of json-server)
        let createdUser = null;
        try {
            const resp = await axios.post('http://127.0.0.1:8000/api/invite-user/', { email, password }, { timeout: 3000 });
            createdUser = resp.data;
            console.log('Saved invited user to DB:', createdUser.id || createdUser);
        } catch (dbErr) {
            console.error('Error saving invited user to DB:', dbErr?.message || dbErr);
            // continue — still attempt to send email
        }

        // Try to send email if SMTP is configured
        if (process.env.EMAIL_USER && process.env.EMAIL_PASSWORD) {
            await transporter.sendMail(mailOptions);
            console.log(`✅ Invitation email sent to ${email}`);
            return res.status(200).json({
                success: true,
                message: `Invitation sent to ${email}`,
                user: createdUser
            });
        } else {
            // If SMTP not configured, just log and return success (for development)
            console.log(`📧 (DEV MODE) Sent invitation to ${email} (password hidden).`);
            return res.status(200).json({
                success: true,
                message: `(Dev Mode) User account created. Email sending not configured.`,
                user: createdUser
            });
        }
    } catch (error) {
        console.error("❌ Error sending invitation:", error);
        res.status(500).json({ error: "Failed to send invitation email" });
    }
});

const PORT = process.env.BACKEND_PORT || 5000;
app.listen(PORT, () => {
    console.log(`🚀 Backend running on http://localhost:${PORT}`);
    console.log(`📧 Email service configured: ${process.env.EMAIL_SERVICE || 'gmail'}`);
});