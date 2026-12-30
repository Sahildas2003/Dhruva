"""Emails from Dhruva to the person: "Your application was sent". It never writes to companies.
Needs two lines in .env: MAIL_USER (a Gmail address) and MAIL_PASSWORD (a Google "app password", not the normal password)."""
import html
import smtplib
from datetime import date
from email.message import EmailMessage
from dotenv import load_dotenv
from db import secret

load_dotenv()


def mail_ready():
    return bool(secret("MAIL_USER") and secret("MAIL_PASSWORD"))


def send_mail(user, subject, text, page):
    # Returns None when it went out, or what went wrong
    to = (user or "").removeprefix("mail:")
    if not mail_ready() or "@" not in to:
        return "Emails are not switched on yet."
    mail = EmailMessage()
    mail["Subject"] = " ".join(subject.split())[:150]
    mail["From"] = f"Dhruva <{secret('MAIL_USER')}>"
    mail["To"] = to
    mail.set_content(text)
    mail.add_alternative(page, subtype="html")
    try:
        with smtplib.SMTP_SSL(secret("MAIL_HOST") or "smtp.gmail.com", 465, timeout=20) as post:
            post.login(secret("MAIL_USER"), secret("MAIL_PASSWORD").replace(" ", ""))
            post.send_message(mail)
    except smtplib.SMTPAuthenticationError:
        return "Google did not accept the app password."
    except (OSError, smtplib.SMTPException):
        return "The email could not be sent. Please check the internet."
    return None


def frame(title, inside):
    return f"<div style='font-family:Arial,sans-serif;max-width:560px;margin:auto;color:#0F172A'><div style='background:#0B1030;color:#FFFFFF;border-radius:14px;padding:22px 26px;font-size:22px;font-weight:bold'>{title}</div><div style='padding:18px 8px;line-height:1.6'>{inside}</div><div style='padding:0 8px;color:#64748B;font-size:13px'>Sent by Dhruva, your job helper.</div></div>"


def tell_applied(user, job):
    # One email for each application that arrived. A mail problem never disturbs the application itself
    if not job or not mail_ready():
        return
    day = f"{date.today():%B %d, %Y}"
    text = f"Your application was sent.\n\nJob: {job['title']}\nCompany: {job['company']}\nPlace: {job['place'] or 'not listed'}\nDate: {day}\nJob post: {job.get('url', '')}\n"
    rows = f"<p>Your application was sent.</p><p><b>{html.escape(job['title'])}</b><br>{html.escape(job['company'])}<br>{html.escape(job['place'] or '')}<br>{day}</p><p><a href='{html.escape(job.get('url', ''), quote=True)}'>Open the job post</a></p>"
    problem = send_mail(user, f"Application sent: {job['title']} at {job['company']}", text, frame("Application sent", rows))
    if problem:
        print("mail:", problem, flush=True)


def send_list(user, rows):
    # The whole tracker in one email. rows = (company, title, place, status, date)
    text = "\n".join(f"{status}: {title} at {company} ({place}), {day}" for company, title, place, status, day in rows)
    lines = "".join(f"<tr><td style='padding:8px;border-bottom:1px solid #E2E6F0'><b>{html.escape(company)}</b><br>{html.escape(title)}</td><td style='padding:8px;border-bottom:1px solid #E2E6F0'>{status}<br><span style='color:#64748B'>{day}</span></td></tr>" for company, title, place, status, day in rows)
    return send_mail(user, f"Your {len(rows)} job applications", text, frame("Your job applications", f"<table style='width:100%;border-collapse:collapse'>{lines}</table>"))
