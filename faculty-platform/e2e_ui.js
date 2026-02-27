import puppeteer from 'puppeteer';
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

(async () => {
  const downloadPath = path.resolve(__dirname, 'tmp_downloads');
  if (!fs.existsSync(downloadPath)) fs.mkdirSync(downloadPath);

  const browser = await puppeteer.launch({ headless: true, args: ['--no-sandbox','--disable-dev-shm-usage'] });
  const page = await browser.newPage();
  const client = await page.target().createCDPSession();
  await client.send('Page.setDownloadBehavior', { behavior: 'allow', downloadPath });

  page.on('dialog', async dialog => { console.log('DIALOG:', dialog.message()); await dialog.accept(); });

  console.log('Opening frontend...');
  const port = process.env.FRONTEND_PORT || 5173;
  const url = `http://localhost:${port}`;
  await page.goto(url, { waitUntil: 'networkidle2' });

  // LOGIN as applicant (test@univ.edu / 123)
  await page.waitForSelector('input[type=email]');
  await page.type('input[type=email]', 'test@univ.edu', { delay: 50 });
  await page.type('input[type=password]', '123', { delay: 50 });
  await Promise.all([ page.click('button[type=submit]'), page.waitForNavigation({ waitUntil: 'networkidle2' }) ]);
  console.log('Logged in as applicant');

  // Open Personal Details step via sidebar
  await page.waitForSelector('.step-menu');
  await page.evaluate(() => {
    const els = Array.from(document.querySelectorAll('.step-menu li'));
    const el = els.find(x => x.textContent && x.textContent.includes('Personal Details'));
    if (el) el.click();
  });
  await page.waitForTimeout(500);

  // Fill key personal fields
  await page.waitForSelector('input[name=fullName]');
  await page.evaluate(() => document.querySelector('input[name=fullName]').value = 'E2E Applicant');
  await page.type('input[name=guardianName]', 'Guardian Name');
  await page.evaluate(() => document.querySelector('input[name=email]').value = 'e2e.applicant@example.com');
  await page.type('input[name=mobile]', '9876543210');
  await page.type('input[name=idNumber]', 'E2E-1234');
  await page.evaluate(() => { const el = document.querySelector('textarea[name=permanentAddress]'); if (el) el.value = '123 Test Lane, Test City'; });

  // Jump to Review & Submit
  await page.evaluate(() => {
    const els = Array.from(document.querySelectorAll('.step-menu li'));
    const el = els.find(x => x.textContent && x.textContent.includes('Review & Submit'));
    if (el) el.click();
  });
  await page.waitForTimeout(500);

  // Ensure declaration and submit
  await page.waitForSelector('#declare');
  await page.click('#declare');
  // Intercept alert by waiting for dialog handler
  console.log('Submitting final application...');
  await page.evaluate(() => {
    const btns = Array.from(document.querySelectorAll('button'));
    const b = btns.find(x => x.textContent && x.textContent.includes('Final Submission'));
    if (b) b.click();
  });
  await page.waitForTimeout(1000);

  // Download PDF
  console.log('Clicking Download PDF...');
  await page.evaluate(() => {
    const btns = Array.from(document.querySelectorAll('button'));
    const b = btns.find(x => x.textContent && x.textContent.includes('Download PDF'));
    if (b) b.click();
  });

  // Wait for file to appear
  const waitForFile = (dir, timeout = 8000) => new Promise((resolve, reject) => {
    const start = Date.now();
    const iv = setInterval(() => {
      const files = fs.readdirSync(dir).filter(f => f.endsWith('.pdf'));
      if (files.length) { clearInterval(iv); resolve(files[0]); }
      if (Date.now() - start > timeout) { clearInterval(iv); reject(new Error('Timeout waiting for PDF')); }
    }, 300);
  });

  let pdfName = null;
  try {
    pdfName = await waitForFile(downloadPath, 8000);
    console.log('PDF downloaded:', pdfName);
  } catch (err) {
    console.warn('PDF not found within timeout');
  }

  // Now test Admin invite via UI
  // Logout
  await page.evaluate(() => { const btn = Array.from(document.querySelectorAll('li')).find(x=>x.textContent && x.textContent.includes('Sign Out')); if (btn) btn.click(); });
  await page.waitForTimeout(500);

  // Login as admin
  await page.waitForSelector('input[type=email]');
  await page.evaluate(()=>{ document.querySelector('input[type=email]').value=''; document.querySelector('input[type=password]').value=''; });
  await page.type('input[type=email]', 'admin@univ.edu', { delay: 50 });
  await page.type('input[type=password]', 'admin', { delay: 50 });
  // Click Admin role button
  await page.evaluate(()=>{ const btns = Array.from(document.querySelectorAll('.d-flex.bg-light button')); const adminBtn = btns.find(b => b.textContent && b.textContent.includes('Admin')); if (adminBtn) adminBtn.click(); });
  await Promise.all([ page.click('button[type=submit]'), page.waitForNavigation({ waitUntil: 'networkidle2' }) ]);
  console.log('Logged in as admin');

  // Navigate to Users view
  await page.waitForSelector('.admin-sidebar');
  await page.evaluate(()=>{ const btns = Array.from(document.querySelectorAll('.admin-sidebar .nav div')); const usersBtn = btns.find(b => b.textContent && b.textContent.includes('Faculty Users')); if (usersBtn) usersBtn.click(); });
  await page.waitForTimeout(500);

  // Fill invite form
  const inviteEmail = `ui.invite.${Date.now()}@example.com`;
  await page.type('input[type=email]', inviteEmail, { delay: 20 });
  const pwdInput = Array.from(await page.$$('input[type=text]')).find(async el => { const val = await (await el.getProperty('value')).jsonValue(); return val === ''; });
  if (pwdInput) await pwdInput.type('UiTemp123', { delay: 20 });
  // Submit invite
  await page.click('button[type=submit]');
  await page.waitForTimeout(1000);

  console.log('Admin invite submitted for:', inviteEmail);

  await browser.close();
  console.log('E2E UI script finished. Downloads folder:', downloadPath, 'pdf:', pdfName);
})();
