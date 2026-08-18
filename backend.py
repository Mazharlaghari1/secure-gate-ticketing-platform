from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
import time
import hashlib
import qrcode
import io
import base64

app = FastAPI(title="SecureGate Backend")
templates = Jinja2Templates(directory="templates")

# In-Memory Databases
users_db = {
    "user1": {"password": "pass123", "role": "USER"},
    "org1": {"password": "org123", "role": "ORGANISER"}
}

events_db = {
    "EVT-01": {
        "title": "Atif Aslam World Tour 2026",
        "category": "Concerts",
        "venue": "Arts Council Open Air",
        "city": "Karachi",
        "date": "25 Oct 2026",
        "time": "08:00 PM IST",
        "price": 3500,
        "image": "https://images.unsplash.com/photo-1540039155733-5bb30b53aa14?auto=format&fit=crop&w=800&q=80",
        "badge": "Selling Fast"
    },
    "EVT-02": {
        "title": "Pak vs India World Cup Screening",
        "category": "Sports",
        "venue": "Gaddafi Stadium Arena",
        "city": "Lahore",
        "date": "12 Nov 2026",
        "time": "06:30 PM IST",
        "price": 2000,
        "image": "https://images.unsplash.com/photo-1508098682722-e99c43a406b2?auto=format&fit=crop&w=800&q=80",
        "badge": "Hot Deal"
    },
    "EVT-03": {
        "title": "Pakistan Tech Summit & AI Expo",
        "category": "Expo",
        "venue": "Marriott Grand Ballroom",
        "city": "Islamabad",
        "date": "05 Dec 2026",
        "time": "10:00 AM IST",
        "price": 5000,
        "image": "https://images.unsplash.com/photo-1511578314322-379afb476865?auto=format&fit=crop&w=800&q=80",
        "badge": "Official Pass"
    },
    "EVT-04": {
        "title": "Standup Comedy Special Live",
        "category": "Comedy",
        "venue": "Alhamra Arts Council",
        "city": "Lahore",
        "date": "18 Dec 2026",
        "time": "09:00 PM IST",
        "price": 1800,
        "image": "https://images.unsplash.com/photo-1585699324551-f6c309eedeca?auto=format&fit=crop&w=800&q=80",
        "badge": "Exclusive"
    }
}

tickets_db = {}

def generate_dynamic_otp(ticket_id: str) -> str:
    time_step = int(time.time() // 20)
    raw_str = f"{ticket_id}-{time_step}-SECUREGATE_SECRET"
    hash_digest = hashlib.sha256(raw_str.encode()).hexdigest()
    return hash_digest[:6].upper()

def generate_qr_base64(data_str: str) -> str:
    img = qrcode.make(data_str)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")

@app.get("/", response_class=HTMLResponse)
async def home_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"events": events_db, "user": None, "role": None}
    )

@app.post("/login-html", response_class=HTMLResponse)
async def login_html(request: Request, username: str = Form(...), password: str = Form(...)):
    user = users_db.get(username)
    if not user or user["password"] != password:
        return HTMLResponse("<div class='p-3 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400 text-xs mb-4 text-center'>❌ Invalid Username or Password</div>")
    
    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={"events": events_db, "user": username, "role": user["role"]}
    )

@app.post("/buy-ticket-html/{event_id}", response_class=HTMLResponse)
async def buy_ticket_html(request: Request, event_id: str, username: str = Form(...)):
    ticket_id = f"TICK-{int(time.time())}"
    txn_id = f"TXN-{hashlib.md5(ticket_id.encode()).hexdigest()[:8].upper()}"
    
    tickets_db[ticket_id] = {
        "user": username,
        "event_id": event_id,
        "transaction_id": txn_id
    }
    
    current_otp = generate_dynamic_otp(ticket_id)
    qr_b64 = generate_qr_base64(f"{ticket_id}|{current_otp}")
    event_info = events_db.get(event_id, {})
    
    return templates.TemplateResponse(
        request=request,
        name="partials/otp_card.html",
        context={
            "ticket_id": ticket_id,
            "otp": current_otp,
            "qr_b64": qr_b64,
            "event_title": event_info.get("title", "Concert Pass"),
            "txn_id": txn_id
        }
    )

@app.get("/otp-partial/{ticket_id}", response_class=HTMLResponse)
async def get_otp_partial(request: Request, ticket_id: str):
    ticket = tickets_db.get(ticket_id)
    if not ticket:
        return HTMLResponse("<p class='text-red-400 text-xs'>Ticket record not found.</p>")
    
    current_otp = generate_dynamic_otp(ticket_id)
    qr_b64 = generate_qr_base64(f"{ticket_id}|{current_otp}")
    event_info = events_db.get(ticket["event_id"], {})
    
    return templates.TemplateResponse(
        request=request,
        name="partials/otp_card.html",
        context={
            "ticket_id": ticket_id,
            "otp": current_otp,
            "qr_b64": qr_b64,
            "event_title": event_info.get("title", "Concert Pass"),
            "txn_id": ticket["transaction_id"]
        }
    )

@app.post("/verify-ticket-html", response_class=HTMLResponse)
async def verify_ticket_html(request: Request, ticket_id: str = Form(...), otp_code: str = Form(...)):
    ticket = tickets_db.get(ticket_id)
    if not ticket:
        return HTMLResponse("<div class='p-4 bg-red-500/10 border border-red-500/30 text-red-400 rounded-xl text-sm font-semibold text-center'>❌ INVALID TICKET ID</div>")
    
    expected_otp = generate_dynamic_otp(ticket_id)
    if otp_code.strip().upper() == expected_otp:
        return HTMLResponse(f"<div class='p-4 bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 rounded-xl text-sm font-bold text-center'>✅ ACCESS GRANTED: Verified Pass for {ticket['user']}</div>")
    else:
        return HTMLResponse("<div class='p-4 bg-red-500/10 border border-red-500/30 text-red-400 rounded-xl text-sm font-semibold text-center'>❌ ACCESS DENIED: Expired or Invalid OTP</div>")