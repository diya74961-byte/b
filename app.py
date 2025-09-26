import streamlit as st
import datetime
import hashlib
import json
import os
from reportlab.lib.pagesizes import landscape, A4
from reportlab.pdfgen import canvas
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import Paragraph, Frame
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.utils import ImageReader

# ---------------- Blockchain ----------------
class Block:
    def __init__(self, index, timestamp, data, previous_hash):
        self.index = index
        self.timestamp = timestamp
        self.data = data
        self.previous_hash = previous_hash
        self.hash = self.calculate_hash()

    def calculate_hash(self):
        s = json.dumps(self.data, sort_keys=True)
        return hashlib.sha256((str(self.index) + str(self.timestamp) + s + str(self.previous_hash)).encode()).hexdigest()

class Blockchain:
    def __init__(self):
        self.chain = [self.create_genesis_block()]

    def create_genesis_block(self):
        return Block(0, str(datetime.datetime.now()), {"name":"Genesis","uid":"0"}, "0")

    def add_block(self, data):
        prev = self.chain[-1]
        new_block = Block(len(self.chain), str(datetime.datetime.now()), data, prev.hash)
        self.chain.append(new_block)
        return new_block

    def verify_certificate(self, name, uid):
        name_q = name.strip().lower()
        uid_q = uid.strip().lower()
        for block in self.chain:
            if isinstance(block.data, dict):
                if block.data.get("name","").strip().lower() == name_q and block.data.get("uid","").strip().lower() == uid_q:
                    return True, block
        return False, None

# ---------------- Certificate generator (centered, wrapped text) ----------------
def generate_certificate_pdf(name, uid, event, out_path, logo_path="Screenshot 2025-06-30 132830.png"):
    width, height = landscape(A4)
    c = canvas.Canvas(out_path, pagesize=(width, height))

    left = 30
    right = width - 30
    top = height - 30
    bottom = 30

    # Outer border
    c.setLineWidth(3)
    c.rect(left, bottom, right-left, top-bottom, stroke=1, fill=0)

    # inner thin border
    c.setLineWidth(1)
    c.rect(left+10, bottom+10, (right-left)-20, (top-bottom)-20, stroke=1, fill=0)

    # Logo top-center inside border
    if os.path.exists(logo_path):
        try:
            logo_w = 110
            logo_h = 110
            c.drawImage(logo_path, (width-logo_w)/2, top-130, width=logo_w, height=logo_h, preserveAspectRatio=True, mask='auto')
        except Exception:
            pass

    # Title
    c.setFont("Helvetica-Bold", 28)
    c.drawCentredString(width/2, top-160, "Certificate of Participation")

    # Prepare body paragraph (center aligned)
    styles = getSampleStyleSheet()
    body_style = ParagraphStyle(
        "body",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=12.5,
        leading=18,
        alignment=TA_CENTER,
        spaceBefore=6,
        spaceAfter=6,
    )

    body_text = ("<para align='center'>This is to proudly certify that<br/><br/>"
    f"<b>{name}</b><br/><br/>"
    f"has been awarded this certificate in recognition of his/her valuable presence and wholehearted participation in <b>{event}</b>, organized by Chandigarh University.<br/><br/>"
    "During the course of this program, he/she has exhibited remarkable enthusiasm, sincerity, and dedication. His/Her willingness to learn, active involvement, and positive attitude have contributed significantly to the success of the event.<br/><br/>"
    "This certificate is a testimony of his/her genuine efforts and constructive engagement, which have left a lasting impression. We truly appreciate the commitment, discipline, and energy demonstrated throughout the activity.<br/><br/>"
    "We extend our warmest congratulations and best wishes for his/her continued personal, academic, and professional growth, and hope that this achievement will inspire further accomplishments in the future.</para>")

    # Frame inside borders for paragraph
    frame_x = left + 60
    frame_y = bottom + 120
    frame_w = (right-left) - 120
    frame_h = (top-bottom) - 300

    p = Paragraph(body_text, body_style)
    f = Frame(frame_x, frame_y, frame_w, frame_h, showBoundary=0)
    f.addFromList([p], c)

    # Signatures
    sig_y = bottom + 70
    c.setFont("Helvetica-Bold", 12)
    c.drawString(left + 80, sig_y+10, "Dr. Vipin Sharma")
    c.setFont("Helvetica", 10)
    c.drawString(left + 80, sig_y-6, "HOD")

    c.setFont("Helvetica-Bold", 12)
    c.drawRightString(right - 80, sig_y+10, "Dr. Divya Dang")
    c.setFont("Helvetica", 10)
    c.drawRightString(right - 80, sig_y-6, "Deputy HOD")

    # Date dynamic (issue date now)
    today = datetime.date.today().strftime("%d-%m-%Y")
    c.setFont("Helvetica", 10)
    c.drawRightString(right - 40, bottom + 30, f"Issued on: {today}")

    c.save()
    return out_path

# ---------------- Streamlit UI & logic ----------------
st.set_page_config(page_title="CU Blockchain Certificates", layout="wide")
st.title("🎓 Chandigarh University — Blockchain Certificate System (Final)")

if "blockchain" not in st.session_state:
    st.session_state.blockchain = Blockchain()

blockchain = st.session_state.blockchain

menu = st.sidebar.radio("Menu", ["Add Certificate", "Verify Certificate", "View Blockchain"])

if menu == "Add Certificate":
    st.header("Issue Certificate")
    name = st.text_input("Student Full Name")
    uid = st.text_input("Student UID (required)")
    event = st.text_input("Event / Course name")

    if st.button("Issue Certificate"):
        if not name.strip() or not uid.strip():
            st.error("Name and UID both required!")
        else:
            rec = {"name": name.strip(), "uid": uid.strip(), "event": event.strip(), "issued_on": datetime.date.today().isoformat()}
            blockchain.add_block(rec)
            pdf_name = f"certificate_{uid.strip()}.pdf"
            generate_certificate_pdf(name.strip(), uid.strip(), event.strip(), pdf_name)
            with open(pdf_name, "rb") as f:
                st.download_button("⬇️ Download Certificate (PDF)", f, file_name=pdf_name, mime="application/pdf")
            st.success(f"Certificate issued for {name} (UID: {uid})")

elif menu == "Verify Certificate":
    st.header("Verify Certificate")
    vname = st.text_input("Name to verify", key="vname")
    vuid = st.text_input("UID to verify", key="vuid")
    if st.button("Verify", key="verifybtn"):
        ok, blk = blockchain.verify_certificate(vname, vuid)
        if ok:
            st.success("✅ Certificate is VALID — found in blockchain")
            st.json(blk.data)
        else:
            st.error("❌ Certificate NOT found. Check Name and UID.")

elif menu == "View Blockchain":
    st.header("Blockchain Ledger")
    for b in blockchain.chain:
        st.write({
            "index": b.index,
            "timestamp": b.timestamp,
            "data": b.data,
            "hash": b.hash,
            "prev_hash": b.previous_hash
        })
