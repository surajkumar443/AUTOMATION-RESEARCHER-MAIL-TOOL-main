from flask import Flask, render_template, request, redirect, url_for
import csv
import os
import requests
import re
from bs4 import BeautifulSoup
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
import time
from urllib.parse import urlparse, urljoin
import threading
from concurrent.futures import ThreadPoolExecutor

app = Flask(__name__)

CSV_FILE = 'researchers_list.csv'
CV_FILE_PATH = 'Dharika_CV.pdf' 
IS_SCRAPING = False
IS_EMAILING = False
db_lock = threading.Lock()

def init_csv_file():
    if not os.path.exists(CSV_FILE) or os.stat(CSV_FILE).st_size == 0:
        with open(CSV_FILE, mode='w', newline='', encoding='utf-8') as file:
            writer = csv.writer(file)
            writer.writerow(['name', 'email', 'topic', 'status'])

def read_researchers_from_csv():
    init_csv_file()
    researchers_list = []
    try:
        with db_lock:
            with open(CSV_FILE, mode='r', encoding='utf-8') as file:
                csv_reader = csv.DictReader(file)
                for row in csv_reader:
                    if row.get('name') and row.get('email'):
                        if not row.get('status'):
                            row['status'] = 'pending'
                        researchers_list.append(row)
    except Exception as e:
        print(f"❌ CSV Read Error: {e}")
    return researchers_list

def update_researcher_status_in_csv(email_to_update, new_status):
    all_rows = read_researchers_from_csv()
    with db_lock:
        with open(CSV_FILE, mode='w', newline='', encoding='utf-8') as file:
            fieldnames = ['name', 'email', 'topic', 'status']
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            for row in all_rows:
                if row['email'] == email_to_update:
                    row['status'] = new_status
                writer.writerow(row)

def perform_scraping_on_url(url):
    try:
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36'
        }
        # Tight 3-second timeout keeps the high-speed loop moving past slow servers
        response = requests.get(url, headers=headers, timeout=3)
        html_content = response.text
        
        ai_keywords = ['artificial intelligence', 'machine learning', 'deep learning', 'computer vision', 
                       'ai/ml', 'aiml', 'neural networks', 'pattern recognition', 'image processing', 
                       'nlp', 'natural language', 'robotics', 'yolo', 'object detection']
        
        page_text_lower = html_content.lower()
        if not any(kw in page_text_lower for kw in ai_keywords):
            return 0

        # Standardize common anti-spam email obfuscation formats
        cleaned_text = re.sub(r'\s*\[at\]\s*', '@', html_content, flags=re.IGNORECASE)
        cleaned_text = re.sub(r'\s*\(at\)\s*', '@', cleaned_text, flags=re.IGNORECASE)
        cleaned_text = re.sub(r'\s*\{\s*at\s*\}\s*', '@', cleaned_text, flags=re.IGNORECASE)
        cleaned_text = re.sub(r'\s*dot\s*', '.', cleaned_text, flags=re.IGNORECASE)
        
        email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,4}'
        found_emails = list(set(re.findall(email_pattern, cleaned_text)))
        
        existing_targets = read_researchers_from_csv()
        existing_emails = [r['email'] for r in existing_targets]
        
        scraped_count = 0
        if found_emails:
            with db_lock:
                with open(CSV_FILE, mode='a', newline='', encoding='utf-8') as file:
                    writer = csv.DictWriter(file, fieldnames=['name', 'email', 'topic', 'status'])
                    for email in found_emails:
                        if email in existing_emails:
                            continue
                        if any(w in email.lower() for w in ["office", "webmaster", "admin", "support", "info", "helpdesk", "admission", "library", "registrar", "nodal", "placement", "career", "exam", "principal", "feedback", "hostel", "warden", "tpo", "contact"]):
                            continue
                            
                        raw_name = email.split('@')[0].replace('.', ' ').replace('_', ' ')
                        guessed_name = "Prof. " + " ".join([w.capitalize() for w in raw_name.split() if not w.isdigit()])
                        
                        writer.writerow({
                            'name': guessed_name,
                            'email': email,
                            'topic': 'AI, ML & Computer Vision Specialist',
                            'status': 'pending'
                        })
                        print(f"🎯 Discovered Profile: {email}")
                        scraped_count += 1
        return scraped_count
    except Exception:
        return 0

def discover_and_crawl_domain(base_url, max_depth_links=4):
    discovered_sublinks = set([base_url])
    parsed_base = urlparse(base_url)
    base_domain = parsed_base.netloc
    
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36'}
        response = requests.get(base_url, headers=headers, timeout=3)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        keywords = ['faculty', 'people', 'staff', 'cs', 'cse', 'ai', 'aiml', 'professor', 'profile', 'directory', 'academic']
        for anchor in soup.find_all('a', href=True):
            href = anchor['href']
            full_url = urljoin(base_url, href)
            parsed_full = urlparse(full_url)
            
            if parsed_full.netloc == base_domain:
                if any(kw in full_url.lower() for kw in keywords):
                    discovered_sublinks.add(full_url)
                    if len(discovered_sublinks) >= max_depth_links:
                        break
    except Exception:
        pass
    return list(discovered_sublinks)

def crawl_pipeline_worker(seed_url):
    try:
        sub_links = discover_and_crawl_domain(seed_url, max_depth_links=3)
        for link in sub_links:
            perform_scraping_on_url(link)
    except Exception:
        pass

def autonomous_background_crawler():
    global IS_SCRAPING
    IS_SCRAPING = True
    init_csv_file()
    
    print("🔮 Initializing Complete Pan-India University Data Grid...")
    
    # 🏢 COMPREHENSIVE NATIONWIDE UNIVERSITY SEED MATRIX
    all_seeds = [
        # --- Tier 1 Government Institutes (IITs, NITs, IIITs) ---
        "https://scai.iitd.ac.in/index.php?pages=faculty",
        "https://www.cse.iitd.ac.in/index.php/2011-12-29-23-19-30/faculty",
        "https://www.cse.iitb.ac.in/people/faculty.php",
        "https://www.cse.iitm.ac.in/faculty.php",
        "https://www.cse.iitk.ac.in/pages/Faculty.html",
        "https://www.cse.iitkgp.ac.in/pages/faculty.php",
        "https://cse.iitr.ac.in/pages/people+faculty",
        "https://www.iitg.ac.in/cse/internet/people/faculty.php",
        "https://www.iitj.ac.in/department/index.php?id=cse&dept=people&cat=faculty",
        "https://cse.iiti.ac.in/?page_id=53",
        "https://cse.iith.ac.in/people/faculty.html",
        "https://www.iitrpr.ac.in/cse/faculty",
        "https://cse.iitgn.ac.in/people/faculty/",
        "https://cvit.iiit.ac.in/people.html",
        "https://www.iiit.ac.in/people/faculty/",
        "https://www.iiitb.ac.in/faculty-members",
        "https://www.iiitd.ac.in/people/faculty",
        "https://www.iiital.ac.in/inner.php?conf=fac",
        "https://www.nitt.edu/home/departments/cse/faculty/",
        "https://cse.nitw.ac.in/people/faculty/",
        "https://www.mnnit.ac.in/index.php/department/csed/faculty",
        "https://www.nitrkl.ac.in/Academic/Department/Faculty.aspx?DepartmentCode=CS",
        "https://www.nitk.ac.in/Computer-Science-and-Engineering-Faculty",
        "https://vnit.ac.in/index.php/department-of-computer-science-engineering/faculty/",
        "https://www.manit.ac.in/computer-science-engineering-faculty",
        "https://www.mnit.ac.in/dept_cse/faculty",
        
        # --- Top Government State Universities & Affiliated Systems ---
        "https://annauniv.edu/Computer/faculty.php",
        "https://jaduniv.edu.in/faculty-list/?dept=Computer%20Science",
        "https://www.dtu.ac.in/Web/Departments/Computer/faculty/",
        "https://www.nsut.ac.in/en/computer-science-engineering-faculty",
        "https://www.coep.org.in/departments/computerit/faculty",
        "https://www.vjti.ac.in/computer-engineering-faculty/",
        "https://www.pec.ac.in/faculty/computer-science",
        "https://www.sgsits.ac.in/index.php/computer-engineering-faculty",
        "https://www.hbtu.ac.in/school_of_engineering/cse/faculty",
        "https://www.bitmesra.ac.in/Show_Department_Faculty_List?cid=1&deptid=68",
        "https://www.isical.ac.in/~cvpr/people.html",
        
        # --- Top Elite Private Universities ---
        "https://vit.ac.in/schools/scope/faculty",
        "https://vitbhopal.ac.in/faculty-members-under-scope/",
        "https://vitap.ac.in/school-of-computer-science-and-engineering-scope-faculty/",
        "https://vithyd.ac.in/faculty-list/",
        "https://www.bits-pilani.ac.in/pilani/computer-science-engineering/faculty/",
        "https://www.bits-pilani.ac.in/hyderabad/computer-science-engineering/faculty/",
        "https://www.bits-pilani.ac.in/goa/computer-science-engineering/faculty/",
        "https://www.srmist.edu.in/faculty-of-engineering-and-technology/department-of-computer-science-engineering/faculty-details/",
        "https://www.manipal.edu/mit/department-faculty/department-of-computer-science-engineering.html",
        "https://www.thapar.edu/departments/school/cased/faculty",
        "https://www.amity.edu/aset/faculty.asp",
        "https://www.lpu.in/schools/computer-application/faculty.php",
        "https://www.chandigarhuniversity.ac.in/engineering/faculty.php",
        "https://www.symbiosis.shiksha/sit/faculty-profiles-computer-science-engineering",
        "https://www.sharda.ac.in/schools/engineering-technology/departments/computer-science-engineering/faculty",
        "https://www.snuchennai.edu.in/school-of-engineering/faculty/",
        "https://www.jiit.ac.in/department-computer-science-engineering-faculty-details",
        "https://www.rvce.edu.in/rvce-cse-faculty-details",
        "https://www.bmsce.ac.in/home/Computer-Science-and-Engineering-Faculty",
        "https://www.nirmauni.ac.in/itnu/department-of-computer-science-engineering/faculty-members/",
        "https://www.psgtech.edu/department.php?dept=CSE&id=2",
        "https://www.sastra.edu/school-of-computing/faculty-profiles.html",
        "https://www.kiit.ac.in/schools/computer-engineering/faculty/"
    ]
    
    print(f"⚡ MAX ACCELERATION ENGAGED: Spreading load across 30 simultaneous worker threads...")
    
    # 🏎️ Supercharged to 30 workers to scan colleges simultaneously
    with ThreadPoolExecutor(max_workers=30) as executor:
        executor.map(crawl_pipeline_worker, all_seeds)
            
    print("🏁 Mass network crawl complete!")
    IS_SCRAPING = False

def send_email_with_cv(server, sender_email, researcher, cv_path):
    msg = MIMEMultipart()
    msg['Subject'] = f"Research Internship Inquiry (Computer Vision & Hazard Detection) - Dharika"
    msg['From'] = sender_email
    msg['To'] = researcher['email']

    custom_body = f"""Dear {researcher['name']},

I hope this email finds you well.

My name is Dharika, and I am currently pursuing my B.Tech 3rd year specializing in Artificial Intelligence and Machine Learning (AIML) at Government Women Engineering College, Ajmer.

I have been following your research work in AI, Machine Learning, and Computer Vision. I am writing to express my earnest interest in pursuing a research internship at your laboratory during my upcoming break. I am highly motivated to work on "Automatic Fire and Real-time Accident Detection Models" or related vision pipelines under your guidance.

To prepare for this, I have gained hands-on experience deploying Python web architectures, data frameworks (Pandas, NumPy, Scikit-Learn), and custom analytical mining engines. I also have a foundational understanding of Convolutional Neural Networks (CNNs) and real-time classification structures. I am eager to apply these automation skills to assist your team's dataset formatting, testing, or model inference routines.

I have attached my CV to this email for your review, summarizing my academic track record (Current CGPA: 8.24) and project experiences.

Thank you very much for your time, support, and consideration.

Sincerely,
Dharika
B.Tech 3rd Year, AIML
Government Women Engineering College, Ajmer
"""
    msg.attach(MIMEText(custom_body, 'plain'))

    try:
        with open(cv_path, "rb") as f:
            attachment = MIMEApplication(f.read(), _subtype="pdf")
            attachment.add_header('Content-Disposition', 'attachment', filename=os.path.basename(cv_path))
            msg.attach(attachment)
    except Exception as e:
        print(f"⚠️ Warning: Could not attach CV file. Error: {e}")

    try:
        server.sendmail(sender_email, researcher['email'], msg.as_string())
        print(f"✅ Email securely sent to: {researcher['email']}")
    except Exception as send_err:
        print(f"❌ Failed to dispatch to {researcher['email']}: {send_err}")

def autonomous_email_worker():
    global IS_EMAILING
    IS_EMAILING = True
    
    YOUR_EMAIL = "dharika2005jaat@gmail.com"
    YOUR_PASSWORD = "nprn rsce ouxx gdnl"
    
    all_targets = read_researchers_from_csv()
    pending_targets = [r for r in all_targets if r['status'] == 'pending']
    
    if not pending_targets:
        IS_EMAILING = False
        return

    try:
        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(YOUR_EMAIL, YOUR_PASSWORD)
            for researcher in pending_targets:
                send_email_with_cv(server, YOUR_EMAIL, researcher, CV_FILE_PATH)
                update_researcher_status_in_csv(researcher['email'], 'mailed')
                time.sleep(4)  # Safeguard interval to avoid mailbox flagging
    except Exception as e:
        print(f"❌ Outbox Thread Exception: {e}")
        
    IS_EMAILING = False

@app.route('/')
def home():
    current_targets = read_researchers_from_csv()
    status_msg = "Idle"
    if IS_SCRAPING:
        status_msg = "Scraping"
    elif IS_EMAILING:
        status_msg = "Sending Emails"
    return render_template('index.html', researchers=current_targets, is_scraping=IS_SCRAPING, email_status=status_msg)

@app.route('/run_autopilot', methods=['POST'])
def run_autopilot():
    global IS_SCRAPING
    if not IS_SCRAPING:
        threading.Thread(target=autonomous_background_crawler, daemon=True).start()
    return redirect(url_for('home'))

@app.route('/send_automated_emails', methods=['POST'])
def send_automated_emails():
    global IS_EMAILING
    if not os.path.exists(CV_FILE_PATH):
        return f"<h3>❌ File Missing Error: Place your resume PDF in the directory as: '{CV_FILE_PATH}'</h3>"
        
    if not IS_EMAILING:
        threading.Thread(target=autonomous_email_worker, daemon=True).start()
    return redirect(url_for('home'))

if __name__ == '__main__':
    app.run(debug=True, port=8080)